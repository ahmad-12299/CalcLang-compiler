"""Runs the compiler phases in order and gathers everything the GUI needs.

    result = analyze(source_text, stage="run")      # stage: "scan" | "parse" | "run" | "compile"

    "run" interprets the tree directly (evaluator).
    "compile" generates bytecode from the tree (codegen) and runs it on the virtual machine.

Phases stop at the first phase that finds errors (a real compiler does the same):
  * lexical errors   -> the parser is not run (it would only give confusing follow-up errors)
  * syntax errors    -> the evaluator / code generator is not run
The GUI never contains compiler logic: it only calls analyze() and displays the result.
"""

from dataclasses import dataclass, field

from core.codegen import Instruction, format_listing, generate
from core.errors import CalcLangError, LexicalError, RuntimeError_, SyntaxError_
from core.evaluator import Evaluator
from core.lexer import Lexer
from core.parser import Parser, Program, format_tree
from core.symbol_table import Symbol, SymbolTable
from core.tokens import Token
from core.vm import VirtualMachine

STAGES = ("scan", "parse", "run", "compile")


@dataclass
class PipelineResult:
    source: str
    stage: str
    tokens: list[Token] = field(default_factory=list)
    lexical_errors: list[LexicalError] = field(default_factory=list)
    program: Program | None = None
    tree_text: str = ""
    syntax_errors: list[SyntaxError_] = field(default_factory=list)
    output: list[str] = field(default_factory=list)
    runtime_errors: list[RuntimeError_] = field(default_factory=list)
    symbols: list[Symbol] = field(default_factory=list)
    bytecode: list[Instruction] = field(default_factory=list)
    bytecode_text: str = ""
    compiled: bool = False      # did the code generator run?
    parsed: bool = False        # did the parser run?
    executed: bool = False      # did the evaluator run?

    @property
    def errors(self) -> list[CalcLangError]:
        """All errors in compiler-phase order."""
        return [*self.lexical_errors, *self.syntax_errors, *self.runtime_errors]

    @property
    def token_count(self) -> int:
        """Number of real tokens (the EOF marker is not counted)."""
        return max(len(self.tokens) - 1, 0)

    @property
    def status(self) -> tuple[str, str]:
        """(message, level) for the header. level is 'ok' or 'error'."""
        lex, syn, run = len(self.lexical_errors), len(self.syntax_errors), len(self.runtime_errors)
        if lex:
            if self.stage == "scan":
                return f"Scan finished with {_plural(lex, 'lexical error')}", "error"
            action = {"parse": "Parsing", "compile": "Compilation"}.get(self.stage, "Run")
            return f"{action} stopped: {_plural(lex, 'lexical error')}", "error"
        if self.stage == "scan":
            return f"Scanned {_plural(self.token_count, 'token')}", "ok"
        if syn:
            action = {"parse": "Parsing failed", "compile": "Compilation failed"}.get(self.stage, "Run stopped")
            return f"{action}: {_plural(syn, 'syntax error')}", "error"
        if self.stage == "parse":
            return "Parsed successfully", "ok"
        if run:
            return "Run stopped: runtime error", "error"
        if self.stage == "compile":
            return (f"Compiled to {_plural(len(self.bytecode), 'instruction')}; "
                    f"ran with {_plural(len(self.output), 'line')} of output"), "ok"
        if self.output:
            return f"Run finished: {_plural(len(self.output), 'line')} of output", "ok"
        return "Run finished: no output", "ok"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def analyze(source: str, stage: str = "run") -> PipelineResult:
    """Run the compiler phases up to and including `stage`."""
    if stage not in STAGES:
        raise ValueError(f"stage must be one of {STAGES}, not {stage!r}")
    result = PipelineResult(source=source, stage=stage)

    # Phase 1: lexical analysis
    result.tokens, result.lexical_errors = Lexer(source).scan()
    if stage == "scan" or result.lexical_errors:
        return result

    # Phase 2: syntax analysis
    parser = Parser(result.tokens)
    result.program = parser.parse_program()
    result.syntax_errors = parser.errors
    result.tree_text = format_tree(result.program)
    result.parsed = True
    if stage == "parse" or result.syntax_errors:
        return result

    table = SymbolTable()
    if stage == "compile":
        # Phase 3 (compiler): code generation, then the virtual machine runs the code
        result.bytecode = generate(result.program)
        result.bytecode_text = format_listing(result.bytecode)
        result.compiled = True
        result.output, result.runtime_errors = VirtualMachine(table).run(result.bytecode)
    else:
        # Phase 3 (interpreter): evaluate the tree directly (also fills the symbol table)
        result.output, result.runtime_errors = Evaluator(table).run(result.program)
    result.symbols = table.entries()
    result.executed = True
    return result
