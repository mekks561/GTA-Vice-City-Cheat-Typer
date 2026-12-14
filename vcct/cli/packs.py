# -*- coding: utf-8 -*-
"""CLI 秘籍包子命令：pack info / validate / diff / import。"""

from __future__ import annotations

import json

from ..const import APP_VER
from ..packs import auto_avoid_hotkeys, diff_pack, merge_pack, pack_record, validate_pack
from .common import _cheats, _store


def cmd_pack_info(args) -> int:
    with open(args.file, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    pack, warns, err = validate_pack(raw, APP_VER)
    if err:
        print(f"✖ {err}")
        return 1
    print(f"包：{pack['name']}  v{pack['pack_version']}  作者={pack['author'] or '—'}  游戏={pack['game'] or '—'}")
    print(f"条目 {len(pack['cheats'])} 条；导出时间 {pack['exported_at'] or '—'}")
    print("前 10 条：" if len(pack["cheats"]) > 10 else "全部条目：")
    for c in pack["cheats"][:10]:
        print(f"  {c['code']:<30} {c['name']}  hotkey={c['hotkey'] or '—'}")
    for w in warns:
        print(f"⚠ {w}")
    return 0


def cmd_pack_validate(args) -> int:
    """严格校验：格式 / 条目 / 校验和。exit 0 = 干净；1 = 不可用；2 = 有警告但仍可用。"""
    with open(args.file, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    pack, warns, err = validate_pack(raw, APP_VER)
    if args.json:
        out = {"ok": err == "", "warnings": warns, "error": err or None}
        if pack is not None:
            out["pack"] = {
                "name": pack["name"],
                "pack_version": pack["pack_version"],
                "cheat_count": len(pack["cheats"]),
                "sha256": pack["sha256"],
            }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if not err else 1
    if err:
        print(f"✖ {err}")
        return 1
    if warns:
        for w in warns:
            print(f"⚠ {w}")
        return 2
    print(f"✔ 包校验通过：{pack['name']}  v{pack['pack_version']}  {len(pack['cheats'])} 条")
    return 0


def cmd_pack_diff(args) -> int:
    """对比包与本地 active profile，统计 new / conflict / same。"""
    with open(args.file, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    pack, warns, err = validate_pack(raw, APP_VER)
    if err:
        print(f"✖ {err}")
        return 1
    store = _store()
    cheats = _cheats(store, args.profile)
    rows = diff_pack(pack, cheats)
    counts = {"new": 0, "conflict": 0, "same": 0}
    for r in rows:
        counts[r["status"]] += 1
    print(f"包 {pack['name']} vs 方案「{args.profile or store.get('active_profile')}」：")
    print(f"  新增 {counts['new']}  冲突 {counts['conflict']}  相同 {counts['same']}  共 {len(rows)}")
    if counts["new"]:
        print("新增：")
        for r in rows:
            if r["status"] == "new":
                print(f"  + {r['code']:<30} {r['name']}")
    if counts["conflict"]:
        print("冲突：")
        for r in rows:
            if r["status"] == "conflict":
                print(f"  ≠ {r['code']:<30} 本地={r['existing'].get('name', '')}  包={r['incoming'].get('name', '')}")
    return 0


def cmd_pack_import(args) -> int:
    """把包合并进 active profile。默认覆盖冲突；加 --dry-run 只打印不落盘。"""
    with open(args.file, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    pack, warns, err = validate_pack(raw, APP_VER)
    if err:
        print(f"✖ {err}")
        return 1
    store = _store()
    cheats = _cheats(store, args.profile)
    rows = diff_pack(pack, cheats)

    overwrite = not args.no_overwrite
    if overwrite and args.avoid_hotkeys:
        pack, changed = auto_avoid_hotkeys(pack, cheats)
        for c in changed:
            print(f"  自动改键：{c['code']} {c['old']} → {c['new'] or '(空)'}")

    selected = [r["code"] for r in rows]
    new_list, counts = merge_pack(cheats, pack, selected, overwrite=overwrite)

    if args.dry_run:
        print(f"（dry-run，未写盘）新增 {counts['added']}  更新 {counts['updated']}  跳过 {counts['skipped']}")
        return 0

    name = args.profile or store.get("active_profile", "默认")
    for p in store["profiles"]:
        if p.get("name") == name:
            p["cheats"] = new_list
            break
    store["packs"] = store.get("packs") or []
    rec = pack_record(pack)
    existing = next((i for i, r in enumerate(store["packs"]) if r.get("name") == rec["name"]), None)
    if existing is None:
        store["packs"].append(rec)
    else:
        store["packs"][existing] = rec

    from ..store import save_store

    save_store(store)
    print(f"✔ 已导入 {pack['name']}：新增 {counts['added']}  更新 {counts['updated']}  跳过 {counts['skipped']}")
    return 0
