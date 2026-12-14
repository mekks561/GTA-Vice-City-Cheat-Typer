# -*- coding: utf-8 -*-
"""CLI 执行入口：main。"""

from __future__ import annotations

from .parser import build_parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"✖ {exc}")
        return 1
