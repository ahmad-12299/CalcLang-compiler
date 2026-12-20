"""Symbol table: remembers every variable the program has assigned.

It is a thin wrapper around a Python dictionary (name -> Symbol), which keeps
insertion order. The GUI's "Symbol Table" tab shows entries().
"""

from dataclasses import dataclass

from core.errors import RuntimeError_


@dataclass
class Symbol:
    name: str
    value: int | float
    type_name: str      # "int" or "float"
    line: int           # line of the declaration, or of the latest assignment


class SymbolTable:
    def __init__(self):
        self._symbols: dict[str, Symbol] = {}

    # ---- insertion / update -----------------------------------------------
    def insert(self, name: str, value: int | float, line: int) -> Symbol:
        """Add a NEW variable. (Programming error if it already exists.)"""
        if name in self._symbols:
            raise ValueError(f"Variable '{name}' already exists; use update()")
        symbol = Symbol(name, value, type(value).__name__, line)
        self._symbols[name] = symbol
        return symbol

    def update(self, name: str, value: int | float, line: int) -> Symbol:
        """Change the value of an EXISTING variable. Also refreshes its type and line."""
        symbol = self._symbols[name]
        symbol.value = value
        symbol.type_name = type(value).__name__
        symbol.line = line
        return symbol

    def assign(self, name: str, value: int | float, line: int) -> Symbol:
        """What 'x = ...;' does: insert if new, otherwise update."""
        if name in self._symbols:
            return self.update(name, value, line)
        return self.insert(name, value, line)

    # ---- lookup -----------------------------------------------------------
    def lookup(self, name: str, line: int | None = None, column: int | None = None) -> Symbol:
        """Find a variable. Raises RuntimeError_ if it was never assigned.
        line/column tell the error message where the variable was USED."""
        try:
            return self._symbols[name]
        except KeyError:
            raise RuntimeError_(f"Variable '{name}' is not defined.", line, column) from None

    def is_defined(self, name: str) -> bool:
        return name in self._symbols

    # ---- inspection -------------------------------------------------------
    def entries(self) -> list[Symbol]:
        """All variables in the order they were first assigned."""
        return list(self._symbols.values())

    def clear(self) -> None:
        self._symbols.clear()

    def __len__(self) -> int:
        return len(self._symbols)

    def __contains__(self, name: str) -> bool:
        return name in self._symbols
