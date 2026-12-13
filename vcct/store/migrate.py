# -*- coding: utf-8 -*-
"""版本化迁移链：v1 → v2 → v3（全部纯函数，不碰磁盘）。"""

from __future__ import annotations

import copy

from ..const import DEFAULT_GAME, STORE_VERSION


# ----------------------------------------------------------------------------
# 1.9-A：版本化迁移链（v1 → v2 → v3）
# ----------------------------------------------------------------------------
class StoreTooNew(Exception):
    """配置来自比当前程序更新的版本——绝不静默降级覆盖用户数据。"""

    def __init__(self, found: int, current: int):
        super().__init__(f"配置文件版本 v{found} 高于本程序支持的 v{current}，请升级程序。")
        self.found = found
        self.current = current


def _version_of(raw: dict) -> int:
    """推断配置版本：缺失 version 时按结构猜（v1 顶层 cheats / v2 有 profiles）。"""
    try:
        v = int(raw.get("version") or 0)
        if v >= 1:
            return v
    except (TypeError, ValueError):
        pass
    if isinstance(raw.get("profiles"), list) and raw["profiles"]:
        return 2
    return 1 if isinstance(raw.get("cheats"), list) else 2


def migrate_v1_to_v2(raw: dict) -> dict:
    """v1 单列表 → v2 多方案（纯函数，不碰磁盘）。"""
    out = copy.deepcopy(raw) if isinstance(raw, dict) else {}
    if not isinstance(out.get("profiles"), list) or not out["profiles"]:
        cheats = out.get("cheats")
        out["profiles"] = [{"name": "默认", "cheats": cheats}] if isinstance(cheats, list) and cheats else []
    out["version"] = 2
    out.setdefault("active_profile", "默认")
    return out


def migrate_v2_to_v3(raw: dict) -> dict:
    """v2 → v3：补 packs / ui / 方案 game 绑定；已有字段原样保留（纯函数）。"""
    out = copy.deepcopy(raw) if isinstance(raw, dict) else {}
    out["version"] = 3
    out.setdefault("packs", [])
    out.setdefault("ui", {})
    out.setdefault("games", [])
    for prof in out.get("profiles") or []:
        if isinstance(prof, dict):
            prof.setdefault("game", DEFAULT_GAME)
    return out


def migrate_store(raw: dict, current: int = STORE_VERSION) -> dict:
    """串行迁移链（**纯函数**：不碰磁盘、不写全局、不修改入参）。

    逐级可测：v1 → v2 → v3；读到更高版本抛 StoreTooNew，由 load_store 转成可读提示。
    """
    if not isinstance(raw, dict):
        raise ValueError("配置顶层不是对象")
    v = _version_of(raw)
    if v > current:
        raise StoreTooNew(v, current)
    out = copy.deepcopy(raw)
    if v < 2:
        out = migrate_v1_to_v2(out)
    if v < 3 <= current:
        out = migrate_v2_to_v3(out)
    out["version"] = current
    return out
