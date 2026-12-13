# -*- coding: utf-8 -*-
"""整包备份导入导出：export → parse 往返不丢方案。"""

from __future__ import annotations

import time

from ..const import APP_NAME, STORE_APP, STORE_VERSION
from .migrate import _version_of
from .normalize import _norm_games, _norm_history, _norm_packs, _norm_strategies, _norm_targets, _norm_today, _norm_ui, normalize_store


def bundle_payload(store: dict) -> dict:
    """整包备份的导出结构：设置 + 全部方案 + 统计 + 当日计数。"""
    return {
        "app": STORE_APP,
        "kind": "bundle",
        "version": STORE_VERSION,
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "settings": dict(store.get("settings") or {}),
        "active_profile": store.get("active_profile", "默认"),
        "profiles": store.get("profiles", []),
        "stats": store.get("stats", {}),
        "today": _norm_today(store.get("today")),
        "games": _norm_games(store.get("games")),
        "packs": _norm_packs(store.get("packs")),
        "ui": _norm_ui(store.get("ui")),
        "history": _norm_history(store.get("history")),
        "targets": _norm_targets(store.get("targets")),
        "strategies": _norm_strategies(store.get("strategies")),
    }


def parse_bundle(raw) -> tuple[dict | None, str]:
    """校验并归一化整包文件，返回 (store, 错误说明)。不写盘、不改动源文件。"""
    if not isinstance(raw, dict):
        return None, "文件顶层不是 JSON 对象。"
    app = str(raw.get("app") or "").strip()
    if app and app != STORE_APP:
        return None, f"这不是 {APP_NAME} 的备份（app={app}）。"
    if isinstance(raw.get("profile"), dict) and not raw.get("profiles"):
        return None, "这是单个方案文件，请用「导入方案」。"
    if not isinstance(raw.get("profiles"), list) or not raw["profiles"]:
        return None, "备份里没有任何方案，无法导入。"
    if _version_of(raw) > STORE_VERSION:
        return None, f"备份来自更新版本（v{_version_of(raw)}），请先升级程序再导入。"
    store = normalize_store(raw)
    if not any(p["cheats"] for p in store["profiles"]):
        return None, "备份里的方案都是空的，已取消导入。"
    return store, ""
