# -*- coding: utf-8 -*-
"""查询与统计：使用次数累计、分组/关键字过滤、排序（全部纯函数）。"""

from __future__ import annotations

import time


def bump_stats(stats: dict, code: str) -> int:
    """累计使用次数，返回新次数（纯函数，便于测试）"""
    key = str(code).upper()
    entry = stats.setdefault(key, {"count": 0, "last": ""})
    entry["count"] = int(entry.get("count", 0)) + 1
    entry["last"] = time.strftime("%Y-%m-%d %H:%M")
    return entry["count"]


def filter_cheats(items: list[dict], group: str = "全部", query: str = "") -> list[dict]:
    """分组 + 关键字（名称/代码/备注/分组，大小写不敏感）叠加过滤。"""
    out = list(items)
    if group and group != "全部":
        out = [c for c in out if (c.get("group") or "自定义") == group]
    q = (query or "").strip().lower()
    if q:
        out = [c for c in out if q in " ".join(str(c.get(k) or "") for k in ("name", "code", "note", "group")).lower()]
    return out


def sorted_cheats(cheats: list[dict], key: str = "count", desc: bool = True, stats: dict | None = None) -> list[dict]:
    """按使用次数 / 最近使用排序（返回副本，不改动原列表顺序由调用方决定）。"""
    stats = stats or {}

    def metric(c: dict):
        if key == "name":
            return str(c.get("name") or "")
        entry = stats.get(str(c.get("code") or "").upper()) or {}
        return entry.get("count", 0) if key == "count" else str(entry.get("last") or "")

    return sorted(cheats, key=metric, reverse=desc)
