# -*- coding: utf-8 -*-
"""CLI 共用层：文件格式常量、store / 方案 / 秘籍取数、两个文件加载器。"""

from __future__ import annotations

import json

from ..core.targets import TARGETS_FILE_FORMAT, TARGETS_FILE_VERSION, load_targets_file
from ..store import load_store

# 具名策略文件格式（独立 JSON，与 pack 风格一致）
_STRAT_FORMAT = "vcct-strategies"
_STRAT_VERSION = 1
_STRAT_LIMIT_IMPORT = 100  # 导入时上限比 store 默认的 20 宽松，避免策略迁移时被截断

# 目标规则文件格式（独立 JSON，与 pack/strategies 风格一致；单一真相在 core.targets）
_TARGET_FORMAT = TARGETS_FILE_FORMAT
_TARGET_VERSION = TARGETS_FILE_VERSION


def _load_targets_file(path: str) -> tuple[list | None, str]:
    """加载并初步校验 targets 文件；返回 (normalized_list 或 None, error_msg)。"""
    return load_targets_file(path)


def _load_strat_file(path: str) -> tuple[dict | None, str]:
    """加载并初步校验策略文件；返回 (strategies_dict 或 None, error_msg)。"""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"文件无法读取或不是合法 JSON：{exc}"
    if not isinstance(raw, dict):
        return None, "顶层不是 JSON 对象"
    fmt = raw.get("format")
    if fmt != _STRAT_FORMAT:
        return None, f"格式标记不对：format={fmt!r}，期望 {_STRAT_FORMAT!r}"
    strat = raw.get("strategies")
    if not isinstance(strat, dict) or not strat:
        return None, "strategies 字段缺失、不是对象或为空"
    return strat, ""


def _store():
    return load_store()


def _profiles(store):
    return store.get("profiles") or []


def _cheats(store, profile: str | None = None):
    name = profile or store.get("active_profile", "默认")
    prof = next((p for p in _profiles(store) if p.get("name") == name), None)
    if prof is None:
        names = "、".join(p.get("name", "") for p in _profiles(store))
        raise ValueError(f"方案「{name}」不存在。可用方案：{names}")
    return prof.get("cheats") or []
