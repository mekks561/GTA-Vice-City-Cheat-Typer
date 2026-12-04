# -*- coding: utf-8 -*-
"""v2.3：目标规则编辑器的纯函数测试（不依赖 tkinter）。"""
from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from vcct.core.targets import (  # noqa: E402
    move_target,
    normalize_targets,  # noqa: F401
    validate_target_rule,
)


STORE = {
    "profiles": [{"name": "默认"}, {"name": "竞速"}],
    "strategies": {"fast": {"kind": "fixed"}, "slow": {"kind": "fixed"}},
}


class TestValidateTargetRule(unittest.TestCase):
    def test_valid_rule_passes(self):
        rule = {
            "pattern": "gta-vc",
            "match_type": "exe",
            "profile_ref": "默认",
            "strategy_ref": "fast",
        }
        self.assertEqual(validate_target_rule(rule, STORE), [])

    def test_empty_pattern_rejected(self):
        rule = {"pattern": "   ", "profile_ref": "默认"}
        self.assertIn("请填写匹配内容", validate_target_rule(rule, STORE))

    def test_unknown_profile_rejected(self):
        rule = {"pattern": "gta-vc", "profile_ref": "不存在的方案"}
        self.assertIn("目标方案不存在", validate_target_rule(rule, STORE))

    def test_unknown_strategy_rejected(self):
        rule = {"pattern": "gta-vc", "profile_ref": "默认", "strategy_ref": "missing"}
        self.assertIn("发送策略不存在", validate_target_rule(rule, STORE))

    def test_bad_match_type_rejected(self):
        rule = {"pattern": "gta-vc", "match_type": "regex", "profile_ref": "默认"}
        errors = validate_target_rule(rule, STORE)
        self.assertTrue(any("匹配方式无效" in e for e in errors))

    def test_strategy_empty_is_allowed(self):
        rule = {"pattern": "gta-vc", "profile_ref": "默认", "strategy_ref": ""}
        self.assertEqual(validate_target_rule(rule, STORE), [])


class TestMoveTarget(unittest.TestCase):
    def setUp(self):
        self.items = [{"name": "a"}, {"name": "b"}, {"name": "c"}]

    def test_move_up(self):
        out = move_target(self.items, 1, -1)
        self.assertEqual([t["name"] for t in out], ["b", "a", "c"])

    def test_move_down(self):
        out = move_target(self.items, 1, 1)
        self.assertEqual([t["name"] for t in out], ["a", "c", "b"])

    def test_top_boundary_noop(self):
        out = move_target(self.items, 0, -1)
        self.assertEqual([t["name"] for t in out], ["a", "b", "c"])

    def test_bottom_boundary_noop(self):
        out = move_target(self.items, 2, 1)
        self.assertEqual([t["name"] for t in out], ["a", "b", "c"])

    def test_original_not_mutated(self):
        move_target(self.items, 0, 1)
        self.assertEqual([t["name"] for t in self.items], ["a", "b", "c"])
