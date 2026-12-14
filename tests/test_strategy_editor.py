# -*- coding: utf-8 -*-
"""v2.3：具名发送策略编辑器的纯函数测试（不依赖 tkinter）。"""

from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from vcct.core.strategy import (  # noqa: E402
    clear_profile_strategy_refs,
    normalize_strategy,  # noqa: F401
    profile_strategy_references,
    rename_profile_strategy_refs,
    rename_strategy_refs,
    resolve_send_strategy,
    resolve_strategy,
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
        targets = [{"name": "a", "strategy_ref": "old"}, {"name": "b", "strategy_ref": "other"}]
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
        targets = [{"name": "a", "strategy_ref": "fast"}, {"name": "b", "strategy_ref": "fast"}, {"name": "c", "strategy_ref": "slow"}]
        self.assertEqual(strategy_references(targets, "fast"), ["a", "b"])

    def test_empty(self):
        self.assertEqual(strategy_references([{"name": "a", "strategy_ref": "x"}], ""), [])
        self.assertEqual(strategy_references([], "fast"), [])


class TestCheatStrategyRef(unittest.TestCase):
    """秘籍（profiles[].cheats）也能引用具名策略：改名/删除必须覆盖到它们。"""

    def setUp(self):
        self.named = {"fast": {"kind": "burst", "interval_ms": 20}, "slow": {"kind": "fixed", "interval_ms": 120}}

    def test_rename_keeps_other_cheat_fields(self):
        cheats = [
            {"name": "满血", "code": "ASPIRINE", "strategy_ref": "fast", "interval_ms": 60, "hotkey": "F1"},
            {"name": "坦克", "code": "PANZER", "strategy_ref": "slow"},
        ]
        out = rename_strategy_refs(cheats, "fast", "burst-fast")
        self.assertEqual(out[0]["strategy_ref"], "burst-fast")
        # 其余字段一个都不能丢，否则编辑会把秘籍配置洗没
        self.assertEqual(out[0]["code"], "ASPIRINE")
        self.assertEqual(out[0]["interval_ms"], 60)
        self.assertEqual(out[0]["hotkey"], "F1")
        self.assertEqual(out[1]["strategy_ref"], "slow")

    def test_reference_count_includes_cheats(self):
        cheats = [{"name": "满血", "strategy_ref": "fast"}, {"name": "坦克"}]
        self.assertEqual(strategy_references(cheats, "fast"), ["满血"])

    def test_resolve_uses_named_strategy(self):
        cheat = {"code": "ASPIRINE", "strategy_ref": "fast"}
        resolved = resolve_strategy(self.named, cheat)
        self.assertEqual(resolved["kind"], "burst")
        self.assertEqual(resolved["interval_ms"], 20)

    def test_resolve_unknown_ref_falls_back(self):
        cheat = {"code": "ASPIRINE", "strategy_ref": "已被删除"}
        self.assertEqual(resolve_strategy(self.named, cheat)["kind"], "fixed")

    def test_inline_strategy_wins_over_ref(self):
        cheat = {"code": "ASPIRINE", "strategy_ref": "fast", "strategy": {"kind": "fixed", "interval_ms": 99}}
        resolved = resolve_strategy(self.named, cheat)
        self.assertEqual(resolved["kind"], "fixed")
        self.assertEqual(resolved["interval_ms"], 99)


class TestProfileStrategyRefs(unittest.TestCase):
    """策略改名/删除要覆盖到每个方案的秘籍，且不能弄断主界面持有的列表引用。"""

    def setUp(self):
        self.profiles = [
            {"name": "默认", "cheats": [{"name": "满血", "code": "ASPIRINE", "strategy_ref": "fast"}]},
            {"name": "备用", "cheats": [{"name": "坦克", "code": "PANZER", "strategy_ref": "fast", "interval_ms": 60}]},
        ]

    def test_rename_spans_all_profiles(self):
        rename_profile_strategy_refs(self.profiles, "fast", "burst-fast")
        for prof in self.profiles:
            self.assertEqual(prof["cheats"][0]["strategy_ref"], "burst-fast")

    def test_rename_keeps_list_identity(self):
        held = self.profiles[0]["cheats"]  # 主界面持有的就是这个对象
        rename_profile_strategy_refs(self.profiles, "fast", "burst-fast")
        self.assertIs(self.profiles[0]["cheats"], held)
        self.assertEqual(held[0]["strategy_ref"], "burst-fast")

    def test_rename_keeps_cheat_fields(self):
        rename_profile_strategy_refs(self.profiles, "fast", "burst-fast")
        cheat = self.profiles[1]["cheats"][0]
        self.assertEqual((cheat["code"], cheat["interval_ms"]), ("PANZER", 60))

    def test_profile_without_cheats_key_does_not_crash(self):
        profiles = [{"name": "空方案"}]
        rename_profile_strategy_refs(profiles, "fast", "x")
        clear_profile_strategy_refs(profiles, "fast")
        self.assertEqual(profiles[0]["cheats"], [])

    def test_clear_removes_ref_only_on_matches(self):
        clear_profile_strategy_refs(self.profiles, "fast")
        self.assertNotIn("strategy_ref", self.profiles[0]["cheats"][0])
        self.assertEqual(self.profiles[0]["cheats"][0]["code"], "ASPIRINE")

    def test_references_span_profiles(self):
        self.assertEqual(profile_strategy_references(self.profiles, "fast"), ["满血", "坦克"])
        self.assertEqual(profile_strategy_references(self.profiles, "不存在"), [])


class TestSendStrategyPriority(unittest.TestCase):
    """发送时的最终策略：内联 > 秘籍引用 > 目标规则引用 > 全局默认。"""

    def setUp(self):
        self.named = {
            "cheat-fast": {"kind": "burst", "interval_ms": 20},
            "rule-slow": {"kind": "fixed", "interval_ms": 150},
        }

    def test_cheat_ref_beats_target_ref(self):
        cheat = {"code": "ASPIRINE", "strategy_ref": "cheat-fast"}
        resolved = resolve_send_strategy(self.named, cheat, "rule-slow")
        self.assertEqual(resolved["kind"], "burst")
        self.assertEqual(resolved["interval_ms"], 20)

    def test_target_ref_used_when_cheat_has_none(self):
        resolved = resolve_send_strategy(self.named, {"code": "ASPIRINE"}, "rule-slow")
        self.assertEqual(resolved["interval_ms"], 150)

    def test_inline_beats_both(self):
        cheat = {"code": "ASPIRINE", "strategy_ref": "cheat-fast", "strategy": {"kind": "fixed", "interval_ms": 99}}
        resolved = resolve_send_strategy(self.named, cheat, "rule-slow")
        self.assertEqual(resolved["interval_ms"], 99)

    def test_unknown_target_ref_falls_back(self):
        resolved = resolve_send_strategy(self.named, {"code": "ASPIRINE"}, "不存在")
        self.assertEqual(resolved["kind"], "fixed")

    def test_no_strategy_anywhere(self):
        self.assertEqual(resolve_send_strategy(self.named, {"code": "ASPIRINE"})["kind"], "fixed")
        self.assertEqual(resolve_send_strategy(None, None)["kind"], "fixed")


if __name__ == "__main__":
    unittest.main()
