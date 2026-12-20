"""Code generator: turns the AST into a list of stack-machine instructions (bytecode).

This is the last phase of a compiler. Instead of computing the answer (the evaluator's
job), it produces a program in another, simpler language that the virtual machine
(core/vm.py) can run later.

The machine has one value stack. Examples (the program text, then its code):

    x = 2 + 3 * 4;        PUSH 2   PUSH 3   PUSH 4   MUL   ADD   STORE x
    print(-x);            LOAD x   NEG   PRINT

The code for an expression is its POST-ORDER walk: code for the operands first, then
the operator. That is exactly the order in which the evaluator visits the tree, so the
precedence and associativity decided by the parser are carried over automatically.

Like the evaluator, the walk uses an explicit stack, so 1+1+1+...+1 does not hit
Python's recursion limit.
"""

from dataclasses import dataclass

from core.parser import Assign, Binary, Number, Print, Program, Unary, Variable

# Binary operator symbol -> instruction name (and back, for the VM).
BINARY_OPCODES = {"+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "^": "POW"}
OPCODE_SYMBOLS = {name: symbol for symbol, name in BINARY_OPCODES.items()}

OPCODES = ("PUSH", "LOAD", "STORE", "NEG", "PRINT", *BINARY_OPCODES.values())


@dataclass
class Instruction:
    opcode: str                       # one of OPCODES
    arg: int | float | str | None     # number for PUSH, variable name for LOAD/STORE, else None
    line: int                         # where in the source this came from
    column: int                       # (the VM uses it for runtime error messages)

    def __str__(self) -> str:
        return self.opcode if self.arg is None else f"{self.opcode} {self.arg}"


def generate(program: Program) -> list[Instruction]:
    """Compile a (syntax-error-free) Program into instructions."""
    code: list[Instruction] = []
    for statement in program.statements:
        if isinstance(statement, Assign):
            _expression(statement.expr, code)
            code.append(Instruction("STORE", statement.name, statement.line, statement.column))
        elif isinstance(statement, Print):
            _expression(statement.expr, code)
            code.append(Instruction("PRINT", None, statement.line, statement.column))
        else:
            raise TypeError(f"Unknown statement: {statement!r}")
    return code


def _expression(root, code: list[Instruction]) -> None:
    """Append the code of one expression (post-order walk with an explicit stack)."""
    work = [(root, False)]                       # (node, children_already_done)
    while work:
        node, children_done = work.pop()
        if isinstance(node, Number):
            code.append(Instruction("PUSH", node.value, node.line, node.column))
        elif isinstance(node, Variable):
            code.append(Instruction("LOAD", node.name, node.line, node.column))
        elif isinstance(node, Unary):
            if not children_done:
                work.append((node, True))
                work.append((node.operand, False))
            elif node.op == "-":
                code.append(Instruction("NEG", None, node.line, node.column))
            # unary + changes nothing, so it produces no instruction
        elif isinstance(node, Binary):
            if not children_done:
                work.append((node, True))
                work.append((node.right, False))
                work.append((node.left, False))
            else:
                code.append(Instruction(BINARY_OPCODES[node.op], None, node.line, node.column))
        else:
            raise TypeError(f"Unknown expression node: {node!r}")


def format_listing(code: list[Instruction]) -> str:
    """Readable listing: address, instruction and the source position it came from."""
    if not code:
        return "(empty program: no instructions)"
    lines = [f"{'ADDR':<6}{'INSTRUCTION':<18}SOURCE", "-" * 40]
    for address, instruction in enumerate(code):
        lines.append(f"{address:04d}  {str(instruction):<18}line {instruction.line}, col {instruction.column}")
    return "\n".join(lines)
