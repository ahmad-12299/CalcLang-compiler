"""Virtual machine: runs the instructions produced by core/codegen.py.

It is a stack machine. It reads instructions one by one:

    PUSH n     push the number n
    LOAD x     push the value of variable x (runtime error if x was never assigned)
    STORE x    pop a value and store it in variable x
    NEG        pop a value, push its negative
    ADD SUB MUL DIV POW   pop two values (right operand on top), push the result
    PRINT      pop a value and add it to the output

The arithmetic is NOT written a second time. The VM calls the same Evaluator code, so
division by zero, size limits and number formatting behave exactly as in the interpreter.
(Tests compare both paths on many programs.)

Usage:
    output_lines, errors = VirtualMachine(symbols).run(code)
"""

from core.codegen import OPCODE_SYMBOLS, Instruction
from core.errors import RuntimeError_
from core.evaluator import Evaluator, format_number
from core.parser import Binary
from core.symbol_table import SymbolTable


class VirtualMachine:
    def __init__(self, symbols: SymbolTable):
        self.symbols = symbols
        self.output: list[str] = []
        self._arithmetic = Evaluator(symbols)      # reused for + - * / ^ and its checks

    def run(self, code: list[Instruction]) -> tuple[list[str], list[RuntimeError_]]:
        """Execute all instructions. Stops at the first runtime error.
        Returns (printed lines, errors). Lines printed BEFORE an error are kept."""
        self.output = []
        stack: list[int | float] = []
        try:
            for instruction in code:
                self._step(instruction, stack)
        except RuntimeError_ as error:
            return self.output, [error]
        return self.output, []

    def _step(self, ins: Instruction, stack: list) -> None:
        op = ins.opcode
        if op == "PUSH":
            stack.append(ins.arg)
        elif op == "LOAD":
            stack.append(self.symbols.lookup(ins.arg, ins.line, ins.column).value)
        elif op == "STORE":
            self.symbols.assign(ins.arg, stack.pop(), ins.line)
        elif op == "NEG":
            stack.append(-stack.pop())
        elif op == "PRINT":
            self.output.append(format_number(stack.pop()))
        elif op in OPCODE_SYMBOLS:
            right = stack.pop()
            left = stack.pop()
            # Evaluator._apply_binary only reads .op, .line and .column of the node.
            node = Binary(OPCODE_SYMBOLS[op], None, None, ins.line, ins.column)
            stack.append(self._arithmetic._apply_binary(node, left, right))
        else:
            raise ValueError(f"Unknown instruction: {op}")
