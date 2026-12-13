# -*- coding: utf-8 -*-
"""白名单归一化：任意版本的脏数据 → 合法 v3 结构（纯函数，不碰磁盘）。"""

from __future__ import annotations

import json
import time

from ..const import DEFAULT_GAME, DEFAULT_SETTINGS, STORE_APP, STORE_VERSION
from ..schema import normalize_cheat
from .defaults import default_cheats
from .migrate import migrate_store


def _safe_int(value, default: int = 0, lo: int = 0, hi: int = 1000) -> int:
    """宽松转 int：脏数据一律回落到 default，绝不让单条坏值毁掉整份配置。"""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return n if lo <= n <= hi else default


def _norm_cheat(item) -> dict | None:
    """配置读取入口：宽松模式（保留旧数据），唯一实现见 vcct/schema.py。"""
    return normalize_cheat(item, source=True)


def _norm_stats(raw) -> dict:
    stats = {}
    if isinstance(raw, dict):
        for code, v in raw.items():
            if isinstance(v, dict) and isinstance(v.get("count"), int):
                stats[str(code).upper()] = {"count": int(v["count"]), "last": str(v.get("last") or "")}
    return stats


def _norm_today(raw) -> dict:
    """当日使用计数（跨天自动归零，由 UI 判定日期是否过期）。"""
    if not isinstance(raw, dict):
        return {"date": "", "count": 0}
    return {"date": str(raw.get("date") or ""), "count": max(0, _safe_int(raw.get("count"), 0))}


# ----------------------------------------------------------------------------
# 1.8：按游戏自动切方案——games 规则表（纯函数，缺省空 = 旧行为）
# ----------------------------------------------------------------------------
def _norm_games(raw) -> list[dict]:
    """归一化游戏规则表。脏数据逐条丢弃，绝不让一条坏规则毁掉整份配置。"""
    out: list[dict] = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict):
            continue
        pattern = str(item.get("pattern") or "").strip()
        if not pattern:
            continue
        match_type = str(item.get("match_type") or "exe").strip().lower()
        if match_type not in ("exe", "title"):
            match_type = "exe"
        out.append(
            {
                "name": str(item.get("name") or pattern),
                "match_type": match_type,
                "pattern": pattern,
                "profile": str(item.get("profile") or "").strip(),
                "enabled": bool(item.get("enabled", True)),
            }
        )
    return out


def match_game_rule(rule: dict, title: str, exe: str) -> bool:
    """单条规则匹配（纯函数）：exe 按进程名、title 按窗口标题，均为大小写不敏感的子串匹配。"""
    if not rule.get("enabled"):
        return False
    hay = (exe if rule.get("match_type") == "exe" else title) or ""
    return str(rule.get("pattern") or "").lower() in hay.lower()


def evaluate_game_rules(games: list[dict], title: str, exe: str) -> dict | None:
    """返回第一条命中的启用规则；都不命中返回 None（纯函数）。"""
    for rule in games or []:
        if match_game_rule(rule, title, exe):
            return rule
    return None


def touch_today(raw, day: str | None = None, bump: bool = True) -> dict:
    """纯函数：把当日计数推进一天/加一次，返回新字典（便于单测）。"""
    day = day or time.strftime("%Y-%m-%d")
    entry = raw if isinstance(raw, dict) else {}
    if str(entry.get("date") or "") != day:
        entry = {"date": day, "count": 0}
    if bump:
        entry["count"] = max(0, _safe_int(entry.get("count"), 0)) + 1
    return entry


def _norm_packs(raw) -> list[dict]:
    """已安装秘籍包记录（只留白名单字段，脏数据逐条丢弃）。"""
    out = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        out.append(
            {
                "name": name,
                "author": str(item.get("author") or ""),
                "game": str(item.get("game") or ""),
                "pack_version": _safe_int(item.get("pack_version"), 1, 0, 9999),
                "sha256": str(item.get("sha256") or ""),
                "imported_at": str(item.get("imported_at") or ""),
            }
        )
    return out


def _norm_targets(raw) -> list[dict]:
    """2.0 目标规则（惰性导入，避开 core.__init__ ↔ store 的循环依赖）。"""
    from ..core.targets import normalize_targets

    return normalize_targets(raw)


def _norm_strategies(raw) -> dict:
    """2.0 具名发送策略表（同上）。"""
    from ..core.strategy import normalize_strategies

    return normalize_strategies(raw)


def _norm_history(raw, limit: int = 50) -> list[dict]:
    """1.8-I 发送历史（最多 50 条，最新在前）。脏记录逐条丢弃。"""
    out: list[dict] = []
    if not isinstance(raw, list):
        return out
    for item in raw:
        if not isinstance(item, dict):
            continue  # 脏记录不计入上限：先过滤再截断
        try:
            elapsed = round(float(item.get("elapsed") or 0), 3)
        except (TypeError, ValueError):
            elapsed = 0.0
        out.append(
            {
                "at": str(item.get("at") or ""),
                "name": str(item.get("name") or ""),
                "code": str(item.get("code") or ""),
                "profile": str(item.get("profile") or ""),
                "result": str(item.get("result") or ""),
                "elapsed": max(0.0, elapsed),
                "detail": str(item.get("detail") or ""),
            }
        )
        if len(out) >= limit:
            break
    return out[:limit]


def _norm_ui(raw) -> dict:
    """UI 偏好（窗口位置 / 列宽），只留白名单字段。"""
    if not isinstance(raw, dict):
        return {}
    cols = raw.get("column_widths")
    geometry = str(raw.get("geometry") or "")
    widths = {str(k): _safe_int(v, 0, 0, 2000) for k, v in cols.items()} if isinstance(cols, dict) else {}
    if not geometry and not widths:
        return {}  # 空值不写进配置，保持与 default_store 一致
    return {"geometry": geometry, "column_widths": widths}


def _v2_cheat_keys() -> tuple[str, ...]:
    return ("id", "name", "code", "hotkey", "group", "note", "interval_ms")


def to_v2(store: dict) -> dict:
    """v3 → v2 降级导出（纯函数）：给仍用 1.6/1.7/1.8 的人留出口。

    丢掉的只有 v3 新字段（packs/ui/per-cheat verified/game/source_pack）；
    games 是 v2 可选字段，旧程序会安全忽略，保留即可。
    """
    keys = _v2_cheat_keys()
    profiles = [
        {"name": str(p.get("name") or "默认"), "cheats": [{k: c.get(k) for k in keys} for c in (p.get("cheats") or [])]}
        for p in (store.get("profiles") or [])
    ]
    return {
        "app": STORE_APP,
        "version": 2,
        "settings": {k: v for k, v in (store.get("settings") or {}).items() if k in DEFAULT_SETTINGS},
        "active_profile": store.get("active_profile", "默认"),
        "profiles": profiles,
        "stats": store.get("stats") or {},
        "today": _norm_today(store.get("today")),
        "games": _norm_games(store.get("games")),
    }


def export_v2(store: dict, path: str) -> None:
    """写出 v2 兼容配置（CLI `--export-v2` 用）。"""
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(to_v2(store), fh, ensure_ascii=False, indent=2)


def _norm_profiles(raw_profiles) -> list[dict]:
    """方案组归一化（纯函数）：读取与保存共用，避免写盘绕过字段清洗。"""
    if isinstance(raw_profiles, list) and raw_profiles:
        profiles = []
        for p in raw_profiles:
            if not isinstance(p, dict):
                continue
            cheats = [c for c in (_norm_cheat(i) for i in (p.get("cheats") or [])) if c]
            name = str(p.get("name") or "").strip() or "未命名"
            profiles.append({"name": name, "cheats": cheats, "game": str(p.get("game") or DEFAULT_GAME)})
    else:
        profiles = [{"name": "默认", "cheats": default_cheats(), "game": DEFAULT_GAME}]
    if not profiles:
        profiles = [{"name": "默认", "cheats": default_cheats(), "game": DEFAULT_GAME}]

    # 方案名去重
    seen_names: set[str] = set()
    for p in profiles:
        name = p["name"]
        i = 2
        while name in seen_names:
            name = f"{p['name']} ({i})"
            i += 1
        p["name"] = name
        seen_names.add(name)
    return profiles


def normalize_store(raw: dict) -> dict:
    """把任意版本的配置字典归一化为 v3（纯函数，不碰磁盘：整包导入也走这里）。"""
    if not isinstance(raw, dict):
        raw = {}
    migrated = migrate_store(raw)
    settings = dict(DEFAULT_SETTINGS)
    settings.update({k: v for k, v in (migrated.get("settings") or {}).items() if k in DEFAULT_SETTINGS})

    # 方案组：v1 已由迁移链包成 profiles；v2/v3 直接读
    profiles = _norm_profiles(migrated.get("profiles"))
    seen_names = {p["name"] for p in profiles}

    active = str(migrated.get("active_profile") or "").strip()
    if active not in seen_names:
        active = profiles[0]["name"]

    return {
        "app": STORE_APP,
        "version": STORE_VERSION,
        "settings": settings,
        "active_profile": active,
        "profiles": profiles,
        "stats": _norm_stats(migrated.get("stats")),
        "today": _norm_today(migrated.get("today")),
        "games": _norm_games(migrated.get("games")),  # 1.8：可选字段，缺省空 = 不自动切
        "packs": _norm_packs(migrated.get("packs")),  # 1.9：已安装秘籍包记录
        "ui": _norm_ui(migrated.get("ui")),  # 1.9：窗口位置 / 列宽
        "history": _norm_history(migrated.get("history")),  # 1.8-I：最近 50 次发送
        "targets": _norm_targets(migrated.get("targets")),  # 2.0：目标应用规则
        "strategies": _norm_strategies(migrated.get("strategies")),  # 2.0：具名发送策略
    }
