# -*- coding: utf-8 -*-
"""CLI 参数解析：build_parser。"""

from __future__ import annotations

import argparse

from ..const import APP_NAME
from .info import cmd_diagnose, cmd_export_v2, cmd_list, cmd_version
from .packs import cmd_pack_diff, cmd_pack_import, cmd_pack_info, cmd_pack_validate
from .rules import (
    cmd_strategies,
    cmd_strategies_export,
    cmd_strategies_import,
    cmd_strategies_validate,
    cmd_targets,
    cmd_targets_export,
    cmd_targets_import,
    cmd_targets_validate,
)
from .send import cmd_send


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vcct", description=f"{APP_NAME} CLI")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("version", help="显示版本").set_defaults(func=cmd_version)
    q = sub.add_parser("list", help="列出秘籍")
    q.add_argument("--profile")
    q.set_defaults(func=cmd_list)
    sub.add_parser("targets", help="列出目标规则（等同 `target list`）").set_defaults(func=cmd_targets)
    # 2.0 目标规则文件操作（独立 JSON，格式 vcct-targets v1）
    tg = sub.add_parser("target", help="目标规则文件操作")
    tg_sub = tg.add_subparsers(dest="target_command")
    tg_ls = tg_sub.add_parser("list", help="本地 store 里的目标规则（等同 `targets`）")
    tg_ls.set_defaults(func=cmd_targets)
    tg_ex = tg_sub.add_parser("export", help="把本地 store 的目标规则导出成 JSON 文件")
    tg_ex.add_argument("file", nargs="?", help="输出路径（默认 targets.json）")
    tg_ex.set_defaults(func=cmd_targets_export)
    tg_vl = tg_sub.add_parser("validate", help="校验目标规则文件格式")
    tg_vl.add_argument("file")
    tg_vl.set_defaults(func=cmd_targets_validate)
    tg_im = tg_sub.add_parser("import", help="导入目标规则文件进本地 store（默认合并）")
    tg_im.add_argument("file")
    tg_im.add_argument("--replace", action="store_true", help="替换模式：先清空现有规则再导入")
    tg_im.add_argument("--dry-run", action="store_true", help="只打印不落盘")
    tg_im.set_defaults(func=cmd_targets_import)
    sub.add_parser("strategies", help="列出具名发送策略（等同 `strategies list`）").set_defaults(func=cmd_strategies)
    # 2.0 具名策略文件操作（独立 JSON，格式 vcct-strategies v1）
    sg = sub.add_parser("strategy", help="具名策略文件操作")
    sg_sub = sg.add_subparsers(dest="strategy_command")
    sg_ls = sg_sub.add_parser("list", help="本地 store 里的具名策略（等同 `strategies`）")
    sg_ls.set_defaults(func=cmd_strategies)
    sg_ex = sg_sub.add_parser("export", help="把本地 store 的具名策略导出成 JSON 文件")
    sg_ex.add_argument("file", nargs="?", help="输出路径（默认 strategies.json）")
    sg_ex.set_defaults(func=cmd_strategies_export)
    sg_vl = sg_sub.add_parser("validate", help="校验策略文件格式")
    sg_vl.add_argument("file")
    sg_vl.set_defaults(func=cmd_strategies_validate)
    sg_im = sg_sub.add_parser("import", help="导入策略文件进本地 store（默认合并，同名覆盖）")
    sg_im.add_argument("file")
    sg_im.add_argument("--replace", action="store_true", help="替换模式：先清空现有策略再导入")
    sg_im.add_argument("--dry-run", action="store_true", help="只打印不落盘")
    sg_im.set_defaults(func=cmd_strategies_import)
    d = sub.add_parser("diagnose", help="一键体检（环境 / 权限 / 前台 / send 历史）")
    d.add_argument("--no-probe", action="store_true", help="跳过注入探针（探针会抢前台约 1 秒）")
    d.set_defaults(func=cmd_diagnose)
    pk = sub.add_parser("pack", help="秘籍包")
    pk_sub = pk.add_subparsers(dest="pack_command", required=True)
    inf = pk_sub.add_parser("info", help="查看包信息")
    inf.add_argument("file")
    inf.set_defaults(func=cmd_pack_info)
    val = pk_sub.add_parser("validate", help="严格校验包（exit 0=干净 / 1=不可用 / 2=有警告）")
    val.add_argument("file")
    val.add_argument("--json", action="store_true", help="机器可读 JSON 输出")
    val.set_defaults(func=cmd_pack_validate)
    dif = pk_sub.add_parser("diff", help="对比包与本地方案，统计 new/conflict/same")
    dif.add_argument("file")
    dif.add_argument("--profile")
    dif.set_defaults(func=cmd_pack_diff)
    imp = pk_sub.add_parser("import", help="真正导入包进本地方案（默认覆盖冲突）")
    imp.add_argument("file")
    imp.add_argument("--profile")
    imp.add_argument("--no-overwrite", action="store_true", help="不覆盖冲突，只导入新增")
    imp.add_argument("--avoid-hotkeys", action="store_true", help="自动改键避免冲突（覆盖模式下）")
    imp.add_argument("--dry-run", action="store_true", help="只打印不落盘")
    imp.set_defaults(func=cmd_pack_import)
    s = sub.add_parser("send", help="发送一条代码（默认预演）")
    s.add_argument("code")
    s.add_argument("--target", help="目标规则名（校验前台）")
    s.add_argument("--strategy", choices=("fixed", "adaptive", "burst"))
    s.add_argument("--interval", type=int)
    s.add_argument("--execute", action="store_true", help="真正注入按键（默认只预演）")
    s.set_defaults(func=cmd_send)
    e = sub.add_parser("export-v2", help="导出 v2 兼容配置")
    e.add_argument("path", nargs="?")
    e.set_defaults(func=cmd_export_v2)
    return p
