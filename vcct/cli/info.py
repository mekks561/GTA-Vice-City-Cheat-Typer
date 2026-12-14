# -*- coding: utf-8 -*-
"""CLI 信息类子命令：version / list / diagnose / export-v2。"""

from __future__ import annotations

import os
import sys

from ..const import APP_NAME, APP_VER, STORE_VERSION
from ..store import export_v2
from .common import _cheats, _store


def cmd_version(_args) -> int:
    print(f"{APP_NAME} v{APP_VER}  (config v{STORE_VERSION})")
    return 0


def cmd_list(args) -> int:
    store = _store()
    cheats = _cheats(store, args.profile)
    print(f"方案「{args.profile or store.get('active_profile')}」共 {len(cheats)} 条：")
    for c in cheats:
        print(f"  {c.get('hotkey') or '—':<18} {c.get('code', ''):<30} {c.get('name', '')}")
    return 0


def cmd_diagnose(args) -> int:
    """CLI 一键体检：打印 diagnose_report（环境 / 权限 / 前台 / 注入探测 / send 历史）。"""
    try:
        from ...vc_cheat_typer import diagnose_report
    except ImportError:
        # 作为顶层模块执行时（python -m vcct.cli diagnose），用绝对导入
        from vc_cheat_typer import diagnose_report  # type: ignore
    probe = not getattr(args, "no_probe", False)
    print("\n".join(diagnose_report(include_probe=probe)))
    return 0


def cmd_export_v2(args) -> int:
    path = args.path or os.path.join(os.path.dirname(sys.argv[0]), "cheats.v2.json")
    export_v2(_store(), path)
    print(f"已导出 v2 兼容配置：{path}")
    return 0
