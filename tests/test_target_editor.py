# -*- coding: utf-8 -*-
"""v2.3：目标规则编辑器的纯函数测试（不依赖 tkinter）。"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from vcct.core.targets import (  # noqa: E402
    TARGETS_FILE_FORMAT,
    TARGETS_FILE_VERSION,
    build_targets_file,
    load_targets_file,
    move_target,
    normalize_targets,  # noqa: F401
    parse_targets_payload,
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


class TestTargetsFileFormat(unittest.TestCase):
    """vcct-targets v1 文件格式的构造 / 解析 / 落盘（界面导入导出与 CLI 共用）。"""

    def test_build_has_header_and_normalized_targets(self):
        doc = build_targets_file(
            [{"name": "VC", "match_type": "exe", "pattern": "gta-vc.exe", "extra": "ignored"}],
            exported_at="2026-01-01 00:00:00",
        )
        self.assertEqual(doc["format"], TARGETS_FILE_FORMAT)
        self.assertEqual(doc["version"], TARGETS_FILE_VERSION)
        self.assertEqual(doc["exported_at"], "2026-01-01 00:00:00")
        self.assertEqual(len(doc["targets"]), 1)
        self.assertNotIn("extra", doc["targets"][0])

    def test_parse_rejects_non_object(self):
        rules, err = parse_targets_payload(["not", "dict"])
        self.assertIsNone(rules)
        self.assertEqual(err, "顶层不是 JSON 对象")

    def test_parse_rejects_wrong_format(self):
        rules, err = parse_targets_payload({"format": "vcct-pack", "targets": []})
        self.assertIsNone(rules)
        self.assertIn("格式标记不对", err)

    def test_parse_rejects_missing_or_empty_targets(self):
        for bad in (
            {"format": TARGETS_FILE_FORMAT},
            {"format": TARGETS_FILE_FORMAT, "targets": []},
            {"format": TARGETS_FILE_FORMAT, "targets": "not-a-list"},
        ):
            rules, err = parse_targets_payload(bad)
            self.assertIsNone(rules)
            self.assertIn("targets 字段缺失", err)

    def test_parse_normalizes_and_drops_dirty_items(self):
        rules, err = parse_targets_payload(
            {
                "format": TARGETS_FILE_FORMAT,
                "targets": [
                    {"name": "VC", "match_type": "EXE", "pattern": "gta-vc.exe"},
                    {"name": "空匹配", "pattern": "   "},
                    "junk",
                ],
            }
        )
        self.assertEqual(err, "")
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0]["match_type"], "exe")
        self.assertEqual(rules[0]["ime_policy"], "disable")

    def test_load_round_trip(self):
        doc = build_targets_file([{"name": "VC", "match_type": "title", "pattern": "Vice City"}])
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            path = fh.name
            json.dump(doc, fh, ensure_ascii=False)
        try:
            rules, err = load_targets_file(path)
            self.assertEqual(err, "")
            self.assertEqual(len(rules), 1)
            self.assertEqual(rules[0]["pattern"], "Vice City")
            self.assertEqual(rules[0]["match_type"], "title")
        finally:
            os.unlink(path)

    def test_load_bad_json_and_missing_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            path = fh.name
            fh.write("{not json")
        try:
            rules, err = load_targets_file(path)
            self.assertIsNone(rules)
            self.assertIn("文件无法读取或不是合法 JSON", err)
        finally:
            os.unlink(path)
        rules, err = load_targets_file(os.path.join(ROOT, "no-such-targets-file.json"))
        self.assertIsNone(rules)
        self.assertIn("文件无法读取或不是合法 JSON", err)
