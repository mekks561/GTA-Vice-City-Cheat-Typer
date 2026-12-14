# -*- coding: utf-8 -*-
"""2.0：发送策略引擎（纯逻辑，零 Win32 / 零 tkinter）。

只暴露 5 个参数（路线图 R2.0.2 的反过度设计约束）：
`kind` / `interval_ms` / `hold_ms` / `pre_delay_ms` / `retries`。

三种策略
--------
* `fixed`    —— 固定间隔（**默认**，行为与 1.9.1 逐项一致，不重试）
* `burst`    —— 整串尽量快（间隔夹到下限、保持时间最短），不重试
* `adaptive` —— 丢字/注入失败时按剩余字符**自动加长间隔**并重试（最多 retries 次）

策略可以放在 `store["strategies"]`（具名，供 target.strategy_ref 引用），
也可以直接写在单条秘籍的 `strategy` 字段上。任何缺省都回落到 fixed + 现有参数。
"""

from __future__ import annotations

from dataclasses import dataclass

from ..sender import SendParams

STRATEGY_KINDS = ("fixed", "adaptive", "burst")
DEFAULT_STRATEGY = "fixed"


@dataclass(frozen=True)
class SendStrategy:
    """一次发送的策略（不可变）。None 值 = 沿用调用方的现有参数。"""

    kind: str = DEFAULT_STRATEGY
    interval_ms: int | None = None
    hold_ms: int | None = None
    pre_delay_ms: int | None = None
    retries: int = 0

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "interval_ms": self.interval_ms,
            "hold_ms": self.hold_ms,
            "pre_delay_ms": self.pre_delay_ms,
            "retries": self.retries,
        }


def _clamp_int(value, lo: int, hi: int, default: int | None = None) -> int | None:
    if value is None or value == "":
        return default
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return min(max(lo, n), hi)


def normalize_strategy(raw) -> dict:
    """任意输入 → 合法策略字典（纯函数）。非法 kind 回落 fixed。"""
    raw = raw if isinstance(raw, dict) else {}
    kind = str(raw.get("kind") or DEFAULT_STRATEGY).strip().lower()
    if kind not in STRATEGY_KINDS:
        kind = DEFAULT_STRATEGY
    return SendStrategy(
        kind=kind,
        interval_ms=_clamp_int(raw.get("interval_ms"), 10, 300),
        hold_ms=_clamp_int(raw.get("hold_ms"), 0, 200),
        pre_delay_ms=_clamp_int(raw.get("pre_delay_ms"), 0, 2000),
        retries=int(_clamp_int(raw.get("retries"), 0, 3, 0) or 0),
    ).to_dict()


def normalize_strategies(raw, limit: int = 20) -> dict:
    """具名策略表（store['strategies']），保留白名单内的名字。"""
    if not isinstance(raw, dict):
        return {}
    out = {}
    for name, spec in list(raw.items())[:limit]:
        key = str(name).strip()
        if key:
            out[key] = normalize_strategy(spec)
    return out


def resolve_strategy(named: dict | None, cheat: dict | None = None) -> dict:
    """秘籍级覆盖 > 具名策略 > fixed 默认（纯函数）。"""
    base = normalize_strategy(cheat.get("strategy") if isinstance(cheat, dict) else None)
    if base["kind"] != DEFAULT_STRATEGY or any(base[k] is not None for k in ("interval_ms", "hold_ms", "pre_delay_ms")):
        return base
    ref = str((cheat or {}).get("strategy_ref") or "") if isinstance(cheat, dict) else ""
    if ref and isinstance(named, dict) and ref in named:
        return normalize_strategy(named[ref])
    return normalize_strategy(None)


def resolve_send_strategy(named, cheat=None, target_ref: str = "") -> dict:
    """发送时最终策略：内联 > 秘籍引用 > 目标规则引用 > 全局默认（纯函数）。

    目标规则的引用只在秘籍自己没指定策略时生效；否则规则会把秘籍级覆盖盖掉。
    """
    cheat = cheat if isinstance(cheat, dict) else {}
    strategy = resolve_strategy(named, cheat)
    if target_ref and not cheat.get("strategy") and not cheat.get("strategy_ref") and isinstance(named, dict) and target_ref in named:
        return normalize_strategy(named[target_ref])
    return strategy


def plan_send(strategy: dict, code: str, base_interval: int, base_pre: int, uppercase: bool = False, attempt: int = 0) -> SendParams:
    """把策略 + 现有参数合成 `SendParams`（纯函数，不碰键盘）。

    `attempt > 0` 表示自适应重试：不再重复前置延迟，且间隔按次数加长。
    """
    s = normalize_strategy(strategy)
    interval = int(s["interval_ms"] if s["interval_ms"] is not None else base_interval)
    pre = int(s["pre_delay_ms"] if s["pre_delay_ms"] is not None else base_pre)
    hold = s["hold_ms"]
    if s["kind"] == "burst":
        interval = min(interval, max(10, 20))
        hold = 8 if hold is None else min(int(hold), 12)
    elif s["kind"] == "adaptive" and attempt > 0:
        interval = min(300, interval + 15 * attempt)
        hold = None if hold is None else min(200, int(hold) + 5 * attempt)
    if attempt > 0:
        pre = 0  # 重试不该再等一次"手指离开修饰键"的前置延迟
    return SendParams.for_code(code, interval, pre, uppercase, hold_ms=hold)


def should_retry(strategy: dict, attempt: int, sent: int, total: int) -> bool:
    """是否还有重试额度（纯函数）。fixed / burst 永不重试。"""
    s = normalize_strategy(strategy)
    if s["kind"] != "adaptive" or sent >= total:
        return False
    return attempt < int(s["retries"] or 0)


def describe_plan(strategy: dict, code: str, base_interval: int, base_pre: int) -> dict:
    """CLI 预演用：返回一次发送计划的纯数据（不执行）。"""
    p = plan_send(strategy, code, base_interval, base_pre)
    return {
        "code": p.code,
        "kind": normalize_strategy(strategy)["kind"],
        "interval_ms": p.interval_ms,
        "hold_ms": p.hold_ms,
        "pre_delay_ms": p.pre_delay_ms,
        "planned_seconds": round((p.pre_delay_ms + len(p.code) * p.interval_ms) / 1000.0, 3),
        "chars": len(p.code),
        "retries": normalize_strategy(strategy)["retries"],
    }


def _append_range_error(errors: list[str], spec: dict, key: str, lo: int, hi: int, label: str, unit: str) -> None:
    """直接检查原始 spec 的数值（不经过 normalize，否则越界会被 clamp 掩盖）。"""
    if key not in spec or spec[key] is None or spec[key] == "":
        return
    try:
        value = int(spec[key])
    except (TypeError, ValueError):
        errors.append(f"{label}必须是整数")
        return
    if not lo <= value <= hi:
        errors.append(f"{label}必须在 {lo}–{hi} {unit}之间")


def validate_strategy_spec(name, spec, existing, old_name: str = "") -> list[str]:
    """校验一条待保存的策略，返回中文错误列表（空列表 = 合法，纯函数）。

    注意：这里刻意直接读取传入的 `spec`，而不是先 `normalize_strategy`，
    因为归一化会把越界值 clamp 到合法区间，导致越界永远检测不出来。
    """
    errors: list[str] = []
    spec = spec if isinstance(spec, dict) else {}
    existing = existing if isinstance(existing, dict) else {}

    key = str(name or "").strip()
    if not key:
        errors.append("请填写策略名称")
    elif key != old_name and key in existing:
        errors.append(f"策略「{key}」已存在")

    _append_range_error(errors, spec, "interval_ms", 10, 300, "发送间隔", "ms")
    _append_range_error(errors, spec, "hold_ms", 0, 200, "按键保持时间", "ms")
    _append_range_error(errors, spec, "pre_delay_ms", 0, 2000, "前置延迟", "ms")
    _append_range_error(errors, spec, "retries", 0, 3, "重试次数", "次")

    return errors


def rename_strategy_refs(targets, old: str, new: str) -> list[dict]:
    """把目标规则里 `strategy_ref == old` 的条目改名，返回新列表（不改原 dict）。"""
    items = targets if isinstance(targets, list) else []
    if not old or old == new:
        return [dict(item) if isinstance(item, dict) else item for item in items]
    out: list[dict] = []
    for item in items:
        if isinstance(item, dict) and item.get("strategy_ref") == old:
            out.append(dict(item, strategy_ref=new))
        else:
            out.append(dict(item) if isinstance(item, dict) else item)
    return out


def strategy_references(targets, name: str) -> list[str]:
    """返回引用了策略 `name` 的规则名列表（纯函数）。"""
    if not name:
        return []
    out: list[str] = []
    for item in targets if isinstance(targets, list) else []:
        if isinstance(item, dict) and item.get("strategy_ref") == name:
            out.append(str(item.get("name") or ""))
    return out


def profile_strategy_references(profiles, name: str) -> list[str]:
    """跨所有方案统计引用了策略 `name` 的秘籍名（纯函数）。"""
    out: list[str] = []
    for prof in profiles if isinstance(profiles, list) else []:
        if isinstance(prof, dict):
            out.extend(strategy_references(prof.get("cheats"), name))
    return out


def rename_profile_strategy_refs(profiles, old: str, new: str) -> None:
    """策略改名：就地同步所有方案里秘籍的 `strategy_ref`。

    主界面持有 `prof["cheats"]` 的列表引用，因此必须改切片而不是重新赋值，
    否则界面仍指向旧列表，改动会静默失效。
    """
    for prof in profiles if isinstance(profiles, list) else []:
        if isinstance(prof, dict):
            cheats = prof.setdefault("cheats", [])
            cheats[:] = rename_strategy_refs(cheats, old, new)


def clear_profile_strategy_refs(profiles, name: str) -> None:
    """策略删除：就地清掉所有方案里指向 `name` 的秘籍引用（回落全局）。"""
    for prof in profiles if isinstance(profiles, list) else []:
        if not isinstance(prof, dict):
            continue
        cheats = prof.setdefault("cheats", [])
        cheats[:] = [
            {k: v for k, v in c.items() if k != "strategy_ref"} if isinstance(c, dict) and c.get("strategy_ref") == name else c
            for c in cheats
        ]
