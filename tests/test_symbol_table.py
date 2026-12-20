"""Tests for core/symbol_table.py. Run: python -m unittest discover tests"""
import unittest

from core.errors import RuntimeError_
from core.symbol_table import SymbolTable


class TestSymbolTable(unittest.TestCase):
    def setUp(self):
        self.table = SymbolTable()

    def test_new_table_is_empty(self):
        self.assertEqual(len(self.table), 0)
        self.assertEqual(self.table.entries(), [])

    def test_insert_and_lookup(self):
        self.table.insert("x", 10, 1)
        symbol = self.table.lookup("x")
        self.assertEqual((symbol.name, symbol.value, symbol.type_name, symbol.line),
                         ("x", 10, "int", 1))

    def test_type_is_recorded(self):
        self.table.insert("i", 3, 1)
        self.table.insert("f", 3.5, 2)
        self.assertEqual(self.table.lookup("i").type_name, "int")
        self.assertEqual(self.table.lookup("f").type_name, "float")

    def test_update_changes_value_type_and_line(self):
        self.table.insert("x", 1, 1)
        self.table.update("x", 2.5, 4)
        symbol = self.table.lookup("x")
        self.assertEqual((symbol.value, symbol.type_name, symbol.line), (2.5, "float", 4))
        self.assertEqual(len(self.table), 1)          # still one variable

    def test_assign_inserts_then_updates(self):
        self.table.assign("x", 1, 1)
        self.table.assign("x", 2, 2)
        self.assertEqual(len(self.table), 1)
        self.assertEqual(self.table.lookup("x").value, 2)

    def test_insert_duplicate_is_rejected(self):
        self.table.insert("x", 1, 1)
        with self.assertRaises(ValueError):
            self.table.insert("x", 2, 2)

    def test_undefined_variable_raises_runtime_error_with_position(self):
        with self.assertRaises(RuntimeError_) as ctx:
            self.table.lookup("y", 3, 7)
        self.assertEqual(ctx.exception.message, "Variable 'y' is not defined.")
        self.assertEqual((ctx.exception.line, ctx.exception.column), (3, 7))

    def test_is_defined_and_contains(self):
        self.table.insert("a", 1, 1)
        self.assertTrue(self.table.is_defined("a"))
        self.assertIn("a", self.table)
        self.assertFalse(self.table.is_defined("b"))
        self.assertNotIn("b", self.table)

    def test_entries_keep_first_assignment_order(self):
        for name in ("b", "a", "c"):
            self.table.assign(name, 1, 1)
        self.table.assign("b", 99, 2)                  # update must not reorder
        self.assertEqual([s.name for s in self.table.entries()], ["b", "a", "c"])

    def test_names_are_case_sensitive(self):
        self.table.assign("x", 1, 1)
        self.assertFalse(self.table.is_defined("X"))

    def test_clear(self):
        self.table.assign("x", 1, 1)
        self.table.clear()
        self.assertEqual(len(self.table), 0)
        with self.assertRaises(RuntimeError_):
            self.table.lookup("x")


if __name__ == "__main__":
    unittest.main()
