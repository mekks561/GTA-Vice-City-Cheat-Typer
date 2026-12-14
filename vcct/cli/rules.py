# -*- coding: utf-8 -*-
"""CLI 规则类子命令：targets / strategies 的 list / export / validate / import。"""

from __future__ import annotations

import json
import time

from ..core.strategy import normalize_strategies
from ..store import save_store
from .common import (
    _STRAT_FORMAT,
    _STRAT_LIMIT_IMPORT,
    _STRAT_VERSION,
    _TARGET_FORMAT,
    _TARGET_VERSION,
    _load_strat_file,
    _load_targets_file,
    _store,
)


def cmd_targets(_args) -> int:
    """list：目标规则速览（无子命令时 fallback 到这个）。"""
    targets = _store().get("targets") or []
    if not targets:
        print("未配置 targets（可在 cheats.json 里添加；旧 games 规则仍照常生效）。")
        return 0
    print(f"共 {len(targets)} 条目标规则：")
    for t in targets:
        flag = "启用" if t.get("enabled") else "停用"
        print(
            f"  [{flag}] {t.get('name')}  {t.get('match_type')}:{t.get('pattern')}"
            f"  → 方案={t.get('profile_ref') or '沿用'} 策略={t.get('strategy_ref') or '沿用'}"
            f"  IME={t.get('ime_policy')} 前台={t.get('require_foreground')}"
        )
    return 0


def cmd_targets_export(args) -> int:
    targets = _store().get("targets") or []
    out = {"format": _TARGET_FORMAT, "version": _TARGET_VERSION, "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"), "targets": targets}
    path = getattr(args, "file", None) or "targets.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(f"✔ 已导出 {len(targets)} 条目标规则到 {path}")
    return 0


def cmd_targets_validate(args) -> int:
    rules, err = _load_targets_file(args.file)
    if err:
        print(f"✖ {err}")
        return 1
    print(f"✔ 目标规则文件通过：{len(rules)} 条合法规则")
    return 0


def cmd_targets_import(args) -> int:
    rules, err = _load_targets_file(args.file)
    if err:
        print(f"✖ {err}")
        return 1
    if not rules:
        print("✖ 文件里没有任何合法目标规则。")
        return 1

    store = _store()
    if getattr(args, "replace", False):
        existing = store.get("targets") or []
        mode_note = f"替换模式：原有 {len(existing)} 条规则全部丢弃"
        merged = rules
    else:
        existing = store.get("targets") or []
        merged = list(existing) + rules
        mode_note = f"合并模式：原有 {len(existing)} + 新增 {len(rules)} = 目标 {len(merged)}"

    print(f"将要 {mode_note}")
    if getattr(args, "dry_run", False):
        print("（dry-run，未写盘）")
        return 0

    store["targets"] = merged
    save_store(store)
    print(f"✔ 目标规则已导入并保存（当前 store 共 {len(merged)} 条）")
    return 0


def cmd_strategies(_args) -> int:
    """list：具名策略速览（无子命令时 fallback 到这个）。"""
    named = _store().get("strategies") or {}
    print(f"具名策略 {len(named)} 个（默认 fixed）：")
    for name, spec in named.items():
        print(f"  {name}: {json.dumps(spec, ensure_ascii=False)}")
    return 0


def cmd_strategies_export(args) -> int:
    named = _store().get("strategies") or {}
    if not named:
        print("本地方案还没有具名策略，导出文件将只有 format 头。")
    out = {"format": _STRAT_FORMAT, "version": _STRAT_VERSION, "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"), "strategies": named}
    path = getattr(args, "file", None) or "strategies.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(f"✔ 已导出 {len(named)} 个策略到 {path}")
    return 0


def cmd_strategies_validate(args) -> int:
    strat, err = _load_strat_file(args.file)
    if err:
        print(f"✖ {err}")
        return 1
    normalized = normalize_strategies(strat, limit=_STRAT_LIMIT_IMPORT)
    dropped = len(strat) - len(normalized)
    print(f"✔ 策略文件通过：{len(normalized)} 个合法策略" + (f"（{dropped} 个非法名被丢弃）" if dropped else ""))
    if dropped:
        return 2
    return 0


def cmd_strategies_import(args) -> int:
    strat, err = _load_strat_file(args.file)
    if err:
        print(f"✖ {err}")
        return 1
    normalized = normalize_strategies(strat, limit=_STRAT_LIMIT_IMPORT)
    if not normalized:
        print("✖ 文件里没有任何合法策略。")
        return 1

    store = _store()
    existing = store.get("strategies") or {}
    if getattr(args, "replace", False):
        merged = dict(normalized)
        overwritten = len(existing)
        mode_note = f"替换模式：原有 {overwritten} 个策略全部丢弃"
    else:
        merged = dict(existing)
        overwritten = 0
        for name in normalized:
            if name in merged:
                overwritten += 1
            merged[name] = normalized[name]
        mode_note = f"合并模式：新增 {len(normalized) - overwritten} / 覆盖 {overwritten}"

    print(f"将要 {mode_note}（目标总数 {len(merged)}）")
    if getattr(args, "dry_run", False):
        print("（dry-run，未写盘）")
        return 0

    store["strategies"] = merged
    save_store(store)
    print(f"✔ 策略已导入并保存（当前 store 共 {len(merged)} 个具名策略）")
    return 0
