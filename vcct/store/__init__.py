# -*- coding: utf-8 -*-
"""1.7：配置数据层——归一化、加载/保存、备份、整包导入导出、统计、过滤。

不依赖 tkinter，可在无桌面环境下测试。

包内分工（纯搬运，逻辑未改）：defaults(出厂值) / migrate(迁移链) /
normalize(归一化 + v2 出口) / bundle(整包) / query(统计·过滤·排序)。
本模块只保留磁盘读写与两个模块级全局：测试会直接改写
`LAST_LOAD_WARNING` / `_FORBID_DEFAULT_SAVE`，放子模块会退化成快照。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time

from ..const import DEFAULT_SETTINGS, STORE_APP, STORE_VERSION
from ..loggingx import append_log, backup_path, data_path
from .bundle import bundle_payload, parse_bundle
from .defaults import default_cheats, default_store
from .migrate import StoreTooNew, _version_of, migrate_store, migrate_v1_to_v2, migrate_v2_to_v3
from .normalize import (
    _norm_cheat,  # noqa: F401  兼容重导出（vc_cheat_typer 仍从这里取）
    _norm_games,
    _norm_history,
    _norm_packs,
    _norm_profiles,
    _norm_strategies,
    _norm_targets,
    _norm_today,
    _norm_ui,
    _safe_int,  # noqa: F401  兼容重导出
    evaluate_game_rules,
    export_v2,
    match_game_rule,
    normalize_store,
    to_v2,
    touch_today,
)
from .query import bump_stats, filter_cheats, sorted_cheats

LAST_LOAD_WARNING = ""  # 最近一次读取配置时的异常说明（供界面提示）
_FORBID_DEFAULT_SAVE = False  # 读到"来自更新版本"的配置时禁止回写，防止静默降级毁数据


def last_load_warning() -> str:
    """读取最近一次加载告警。

    必须用函数而不是 `from vcct.store import LAST_LOAD_WARNING`：
    load_store 会重新绑定这个全局，按值导入拿到的永远是导入那一刻的空串。
    """
    return LAST_LOAD_WARNING


def quarantine_corrupt(path: str) -> str:
    """把无法解析的配置改名留存，返回新路径；改名失败返回空串。"""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    target = os.path.join(os.path.dirname(path), f"cheats.corrupt-{stamp}.json")
    try:
        os.replace(path, target)
        return target
    except OSError:
        return ""


def backup_before_migration(path: str, version: int) -> str:
    """升 v3 前留一份**迁移前原件**（只留第一次，不覆盖）。返回备份路径或空串。"""
    target = os.path.join(os.path.dirname(path), f"cheats.v{version}.bak.json")
    if os.path.exists(target):
        return target
    try:
        shutil.copyfile(path, target)
        return target
    except OSError:
        return ""


def load_store(path: str | None = None) -> dict:
    """读取配置并归一化为 v3；损坏/来自更高版本的文件绝不静默丢数据。"""
    global LAST_LOAD_WARNING, _FORBID_DEFAULT_SAVE
    LAST_LOAD_WARNING = ""
    path = path or data_path()
    if path == data_path():
        _FORBID_DEFAULT_SAVE = False
    if not os.path.exists(path):
        store = default_store()
        save_store(store, path)
        return store
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except Exception as exc:
        moved = quarantine_corrupt(path)
        LAST_LOAD_WARNING = (
            f"配置文件无法解析（{exc}）。"
            + (f"原文件已保留为 {os.path.basename(moved)}。" if moved else "原文件保留在原处。")
            + " 已载入默认秘籍表。"
        )
        append_log(LAST_LOAD_WARNING, "ERROR")
        return default_store()
    if not isinstance(raw, dict):
        moved = quarantine_corrupt(path)
        LAST_LOAD_WARNING = (
            "配置文件结构不正确（顶层不是对象）。"
            + (f"原文件已保留为 {os.path.basename(moved)}。" if moved else "")
            + " 已载入默认秘籍表。"
        )
        append_log(LAST_LOAD_WARNING, "ERROR")
        return default_store()

    found = _version_of(raw)
    if found > STORE_VERSION:
        LAST_LOAD_WARNING = (
            f"配置来自更新版本（v{found}），本程序最高支持 v{STORE_VERSION}。请升级程序；本次只载入默认数据，且**不会回写**你的配置文件。"
        )
        append_log(LAST_LOAD_WARNING, "ERROR")
        if path == data_path():
            _FORBID_DEFAULT_SAVE = True
        return default_store()
    if found < STORE_VERSION:
        saved = backup_before_migration(path, found)
        if saved:
            append_log(f"配置升级备份：{saved}（迁移前原件，v{found} → v{STORE_VERSION}）", "INFO")
    return normalize_store(raw)


def save_store(store: dict, path: str | None = None) -> None:
    """写 v3 配置；读到"来自更新版本"的配置时禁止回写默认路径（防静默降级）。"""
    if path is None and _FORBID_DEFAULT_SAVE:
        append_log("已阻止回写：配置来自更新版本，避免用默认数据覆盖用户文件。", "WARN")
        return
    path = path or data_path()
    settings = {k: v for k, v in (store.get("settings") or {}).items() if k in DEFAULT_SETTINGS}
    payload = {
        "app": STORE_APP,
        "version": STORE_VERSION,
        "settings": settings,
        "active_profile": store.get("active_profile", "默认"),
        "profiles": _norm_profiles(store.get("profiles")),
        "stats": store.get("stats", {}),
        "today": _norm_today(store.get("today")),
        "games": _norm_games(store.get("games")),
        "packs": _norm_packs(store.get("packs")),
        "ui": _norm_ui(store.get("ui")),
        "history": _norm_history(store.get("history")),
        "targets": _norm_targets(store.get("targets")),
        "strategies": _norm_strategies(store.get("strategies")),
    }
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        if os.path.exists(path):  # 覆盖前留一版，误操作/损坏可回滚
            try:
                shutil.copyfile(path, backup_path(path))
            except OSError:
                pass
        os.replace(tmp, path)
    except Exception as exc:  # 保存失败不该让工具崩掉
        print("保存配置失败:", exc, file=sys.stderr)
        append_log(f"保存配置失败: {exc}", "ERROR")


__all__ = [
    "LAST_LOAD_WARNING",
    "StoreTooNew",
    "backup_before_migration",
    "bump_stats",
    "bundle_payload",
    "default_cheats",
    "default_store",
    "evaluate_game_rules",
    "export_v2",
    "filter_cheats",
    "last_load_warning",
    "load_store",
    "match_game_rule",
    "migrate_store",
    "migrate_v1_to_v2",
    "migrate_v2_to_v3",
    "normalize_store",
    "parse_bundle",
    "quarantine_corrupt",
    "save_store",
    "sorted_cheats",
    "to_v2",
    "touch_today",
]
