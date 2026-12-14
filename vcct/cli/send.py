# -*- coding: utf-8 -*-
"""CLI 发送子命令：send（默认预演，`--execute` 才真正注入）。"""

from __future__ import annotations

import json
import time

from ..core.strategy import describe_plan, normalize_strategy, plan_send, resolve_strategy
from ..core.targets import evaluate_targets
from .common import _cheats, _store


def cmd_send(args) -> int:
    store = _store()
    code = args.code.strip().upper()
    if not code or not code.isalnum():
        print("✖ 代码只能包含字母/数字。")
        return 1
    target = None
    if args.target:
        targets = store.get("targets") or []
        target = next((t for t in targets if t.get("name") == args.target), None)
        if target is None:
            print(f"✖ 目标「{args.target}」不存在（用 `vcct.cli targets` 查看）。")
            return 1

    cheat = next((c for c in _cheats(store) if c.get("code") == code), None)
    strategy = resolve_strategy(store.get("strategies"), cheat or {})
    base_interval = args.interval or int(store["settings"].get("char_interval_ms", 45))
    base_pre = int(store["settings"].get("pre_delay_ms", 180))
    if args.strategy:
        strategy = normalize_strategy(dict(strategy, kind=args.strategy))
    plan = describe_plan(strategy, code, base_interval, base_pre)
    print("发送计划：" + json.dumps(plan, ensure_ascii=False))

    if target:
        from ..winapi import foreground_info

        title, exe = foreground_info()
        hit = evaluate_targets([target], title, exe)
        if not hit:
            print(f"✖ 前台窗口不匹配目标规则（当前 {title!r} / {exe}）。")
            return 1
        print(f"✔ 前台匹配：{title!r} / {exe}")

    if not args.execute:
        print("（预演模式，未发送任何按键。确认无误后加 --execute 真正注入。）")
        return 0

    from ..winapi import ImeGuard, release_modifiers, send_key, user32, vk_for_char
    from ..sender import type_text

    hwnd = user32.GetForegroundWindow() or 0
    sp = plan_send(strategy, code, base_interval, base_pre, attempt=0)
    release_modifiers()
    with ImeGuard(hwnd, True):
        sent = type_text(sp, None, send_key=send_key, sleep=time.sleep, lookup_vk=vk_for_char)
    print(f"✔ 已发送 {sent}/{len(code)} 字符")
    return 0
