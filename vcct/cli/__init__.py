# -*- coding: utf-8 -*-
"""2.0：命令行入口（零第三方依赖）。

    python -m vcct.cli version
    python -m vcct.cli list [--profile NAME]
    python -m vcct.cli targets
    python -m vcct.cli strategies
    python -m vcct.cli pack info <file.vcpack>
    python -m vcct.cli send <CODE> [--target NAME] [--execute] [--interval MS]
    python -m vcct.cli export-v2 [path]

安全约定：`send` 默认只**预演**参数，不碰键盘；必须显式 `--execute` 才会真正注入，
避免脚本误触发时把代码打进当前正在编辑的窗口。带 `--target` 时会校验前台窗口。

实现按职责拆成 common / info / rules / packs / send / parser / runner 子模块，
本文件只做重导出，保持 `from vcct.cli import main, cmd_xxx` 的旧访问路径不变。
"""

from __future__ import annotations

from .common import _STRAT_FORMAT, _STRAT_LIMIT_IMPORT, _STRAT_VERSION  # noqa: F401
from .common import _TARGET_FORMAT, _TARGET_VERSION  # noqa: F401
from .common import _cheats, _load_strat_file, _load_targets_file, _profiles, _store  # noqa: F401
from .info import cmd_diagnose, cmd_export_v2, cmd_list, cmd_version
from .packs import cmd_pack_diff, cmd_pack_import, cmd_pack_info, cmd_pack_validate
from .parser import build_parser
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
from .runner import main
from .send import cmd_send

__all__ = [
    "main",
    "build_parser",
    "cmd_version",
    "cmd_list",
    "cmd_targets",
    "cmd_targets_export",
    "cmd_targets_validate",
    "cmd_targets_import",
    "cmd_strategies",
    "cmd_strategies_export",
    "cmd_strategies_validate",
    "cmd_strategies_import",
    "cmd_pack_info",
    "cmd_pack_validate",
    "cmd_pack_diff",
    "cmd_pack_import",
    "cmd_send",
    "cmd_diagnose",
    "cmd_export_v2",
]
