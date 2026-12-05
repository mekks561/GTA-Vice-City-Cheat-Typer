# -*- coding: utf-8 -*-
"""v2.3：具名发送策略编辑器的纯函数测试（不依赖 tkinter）。"""
from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from vcct.core.strategy import (  # noqa: E402
    normalize_strategy,  # noqa: F401
    rename_strategy_refs,
    strategy_references,
    validate_strategy_spec,
)


class TestValidateStrategySpec(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_strategy_spec("fast", {"kind": "burst"}, {}), [])

    def test_empty_name(self):
        errors = validate_strategy_spec("  ", {"kind": "fixed"}, {})
        self.assertTrue(errors)
        self.assertIn("请填写策略名称", errors)

    def test_duplicate_name(self):
        errors = validate_strategy_spec("fast", {"kind": "fixed"}, {"fast": {}}, old_name="")
        self.assertTrue(any("已存在" in e for e in errors))

    def test_rename_conflict(self):
        errors = validate_strategy_spec("slow", {"kind": "fixed"}, {"fast": {}, "slow": {}}, old_name="fast")
        self.assertTrue(any("已存在" in e for e in errors))

    def test_rename_to_self_ok(self):
        self.assertEqual(validate_strategy_spec("fast", {"kind": "fixed"}, {"fast": {}}, old_name="fast"), [])

    def test_out_of_range(self):
        errors = validate_strategy_spec("fast", {"kind": "fixed", "interval_ms": 999}, {})
        self.assertTrue(errors)


class TestRenameStrategyRefs(unittest.TestCase):
    def test_rewrites(self):
        targets = [
            {"name": "a", "strategy_ref": "old"},
            {"name": "b", "strategy_ref": "other"},
        ]
        out = rename_strategy_refs(targets, "old", "new")
        self.assertEqual(out[0]["strategy_ref"], "new")
        self.assertEqual(out[1]["strategy_ref"], "other")

    def test_no_match_returns_same(self):
        targets = [{"name": "a", "strategy_ref": "other"}]
        self.assertEqual(rename_strategy_refs(targets, "old", "new"), targets)

    def test_does_not_mutate_input(self):
        targets = [{"name": "a", "strategy_ref": "old"}]
        rename_strategy_refs(targets, "old", "new")
        self.assertEqual(targets[0]["strategy_ref"], "old")


class TestStrategyReferences(unittest.TestCase):
    def test_collects_names(self):
        targets = [
            {"name": "a", "strategy_ref": "fast"},
            {"name": "b", "strategy_ref": "fast"},
            {"name": "c", "strategy_ref": "slow"},
        ]
        self.assertEqual(strategy_references(targets, "fast"), ["a", "b"])

    def test_empty(self):
        self.assertEqual(strategy_references([{"name": "a", "strategy_ref": "x"}], ""), [])
        self.assertEqual(strategy_references([], "fast"), [])


if __name__ == "__main__":
    unittest.main()
