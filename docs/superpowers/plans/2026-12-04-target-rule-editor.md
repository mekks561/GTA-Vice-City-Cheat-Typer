# v2.3 目标规则编辑器 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把「游戏」页升级为直接编辑 `store["targets"]` 的目标规则页，提供全字段编辑弹窗、优先级排序与匹配测试。

**Architecture:** 校验与排序逻辑抽成 `vcct/core/targets.py` 中的纯函数（零 tkinter，可单测）；UI 只负责收集字段、调用纯函数、写 `store` 并 `persist()`。`games` 数据保留，仅保留「从 games 迁移」按钮。

**Tech Stack:** Python 3.8+ / tkinter / unittest / ruff

**Spec:** `docs/superpowers/specs/2026-12-04-target-rule-editor-design.md`

---

## 文件结构

| 文件 | 责任 |
| --- | --- |
| `vcct/core/targets.py` | 新增 `validate_target_rule` / `move_target` 纯函数 |
| `vcct/core/__init__.py` | 导出两个新函数 |
| `tests/test_target_editor.py` | 新文件，只测纯函数 |
| `vc_cheat_typer.py` | `GameRuleDialog` 改造 + `_page_games` 重写 |
| `README.md` / `docs/PACK-FORMAT.md` | 同步「目标规则页」描述 |

---

### Task 1: 规则校验纯函数

**Files:**
- Modify: `vcct/core/targets.py`（末尾追加）
- Test: `tests/test_target_editor.py`（新建）

- [ ] **Step 1: 写失败测试**

新建 `tests/test_target_editor.py`：

```python
# -*- coding: utf-8 -*-
"""v2.3：目标规则编辑器的纯函数测试（不依赖 tkinter）。"""
from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from vcct.core.targets import (  # noqa: E402
    move_target,
    normalize_targets,
    validate_target_rule,
)


STORE = {
    "profiles": [{"name": "默认"}, {"name": "竞速"}],
    "strategies": {"fast": {"kind": "fixed"}, "slow": {"kind": "fixed"}},
}


class TestValidateTargetRule(unittest.TestCase):
    def test_valid_rule_passes(self):
        rule = {
            "pattern": "gta-vc",
            "match_type": "exe",
            "profile_ref": "默认",
            "strategy_ref": "fast",
        }
        self.assertEqual(validate_target_rule(rule, STORE), [])

    def test_empty_pattern_rejected(self):
        rule = {"pattern": "   ", "profile_ref": "默认"}
        self.assertIn("请填写匹配内容", validate_target_rule(rule, STORE))

    def test_unknown_profile_rejected(self):
        rule = {"pattern": "gta-vc", "profile_ref": "不存在的方案"}
        self.assertIn("目标方案不存在", validate_target_rule(rule, STORE))

    def test_unknown_strategy_rejected(self):
        rule = {"pattern": "gta-vc", "profile_ref": "默认", "strategy_ref": "missing"}
        self.assertIn("发送策略不存在", validate_target_rule(rule, STORE))

    def test_bad_match_type_rejected(self):
        rule = {"pattern": "gta-vc", "match_type": "regex", "profile_ref": "默认"}
        errors = validate_target_rule(rule, STORE)
        self.assertTrue(any("匹配方式无效" in e for e in errors))

    def test_strategy_empty_is_allowed(self):
        rule = {"pattern": "gta-vc", "profile_ref": "默认", "strategy_ref": ""}
        self.assertEqual(validate_target_rule(rule, STORE), [])
```

- [ ] **Step 2: 运行确认失败**

```powershell
python -m unittest tests.test_target_editor -v
```

预期：`ImportError: cannot import name 'validate_target_rule'`。

- [ ] **Step 3: 实现**

在 `vcct/core/targets.py` 末尾追加：

```python
def validate_target_rule(rule: dict, store: dict | None = None) -> list[str]:
    """校验一条待保存的目标规则，返回错误文案列表（空列表 = 通过）。

    纯函数，不做归一化——归一化由 `normalize_targets` 负责。
    """
    store = store or {}
    errors: list[str] = []

    pattern = str(rule.get("pattern") or "").strip()
    if not pattern:
        errors.append("请填写匹配内容")

    match_type = str(rule.get("match_type") or "exe").strip().lower()
    if match_type not in MATCH_TYPES:
        errors.append(f"匹配方式无效：{match_type}")

    profile = str(rule.get("profile_ref") or "")
    names = {p.get("name") for p in (store.get("profiles") or [])}
    if not profile or profile not in names:
        errors.append("目标方案不存在")

    ref = str(rule.get("strategy_ref") or "")
    if ref and ref not in (store.get("strategies") or {}):
        errors.append("发送策略不存在")

    return errors
```

- [ ] **Step 4: 运行确认通过**

```powershell
python -m unittest tests.test_target_editor -v
```

预期：6 条 `ok`。

---

### Task 2: 排序纯函数与导出

**Files:**
- Modify: `vcct/core/targets.py`
- Modify: `vcct/core/__init__.py`
- Test: `tests/test_target_editor.py`

- [ ] **Step 1: 写失败测试**

在 `tests/test_target_editor.py` 追加：

```python
class TestMoveTarget(unittest.TestCase):
    def setUp(self):
        self.items = [{"name": "a"}, {"name": "b"}, {"name": "c"}]

    def test_move_up(self):
        out = move_target(self.items, 1, -1)
        self.assertEqual([t["name"] for t in out], ["b", "a", "c"])

    def test_move_down(self):
        out = move_target(self.items, 1, 1)
        self.assertEqual([t["name"] for t in out], ["a", "c", "b"])

    def test_top_boundary_noop(self):
        out = move_target(self.items, 0, -1)
        self.assertEqual([t["name"] for t in out], ["a", "b", "c"])

    def test_bottom_boundary_noop(self):
        out = move_target(self.items, 2, 1)
        self.assertEqual([t["name"] for t in out], ["a", "b", "c"])

    def test_original_not_mutated(self):
        move_target(self.items, 0, 1)
        self.assertEqual([t["name"] for t in self.items], ["a", "b", "c"])
```

- [ ] **Step 2: 运行确认失败**

```powershell
python -m unittest tests.test_target_editor.TestMoveTarget -v
```

预期：`ImportError: cannot import name 'move_target'`。

- [ ] **Step 3: 实现并导出**

`vcct/core/targets.py` 追加：

```python
def move_target(items: list[dict], index: int, delta: int) -> list[dict]:
    """返回交换后的新列表；越界或无效索引时返回原顺序副本。"""
    out = list(items or [])
    if delta == 0 or index < 0 or index >= len(out):
        return out
    dest = index + delta
    if dest < 0 or dest >= len(out):
        return out
    out[index], out[dest] = out[dest], out[index]
    return out
```

`vcct/core/__init__.py` 的 `from .targets import (...)` 块加入 `move_target`、`validate_target_rule`（保持字母序），并在 `__all__` 列表对应位置加入两个名字。

- [ ] **Step 4: 运行确认通过**

```powershell
python -m unittest tests.test_target_editor -v
```

预期：11 条 `ok`。

- [ ] **Step 5: 提交**

```powershell
git add vcct/core/targets.py vcct/core/__init__.py tests/test_target_editor.py
git commit -m "feat(core): 目标规则校验与排序纯函数"
```

---

### Task 3: 改造 GameRuleDialog 覆盖 targets 全字段

**Files:**
- Modify: `vc_cheat_typer.py:518-586`（整个类替换）
- Modify: `vc_cheat_typer.py:166-171`（import 块）

- [ ] **Step 1: 补 import**

将 `vc_cheat_typer.py` 第 166-171 行的 targets import 块改为：

```python
from vcct.core.targets import (  # noqa: F401
    evaluate_targets,
    move_target,
    normalize_targets,
    resolve_target,
    targets_from_games,
    validate_target_rule,
)
```

- [ ] **Step 2: 整体替换 GameRuleDialog**

用以下实现替换 `vc_cheat_typer.py` 第 518-586 行的 `class GameRuleDialog`：

```python
class GameRuleDialog(tk.Toplevel):
    """目标规则编辑弹窗（v2.3：覆盖 targets 全字段）。"""

    def __init__(self, master, app: "CheatApp", rule: dict | None):
        super().__init__(master)
        self.app = app
        self.result: dict | None = None
        rule = rule or {}
        self.title("编辑目标规则" if rule else "添加目标规则")
        self.resizable(False, False)
        self.transient(master)
        bind_dialog_keys(self)
        self.configure(bg="#f5f6f8")
        self.grab_set()

        body = tk.Frame(self, bg="#ffffff", padx=20, pady=16)
        body.pack(fill="both", expand=True, padx=12, pady=12)
        body.columnconfigure(1, weight=1)

        profiles = [p["name"] for p in app.store.get("profiles") or []]
        strategies = ["(跟随全局)"] + sorted((app.store.get("strategies") or {}).keys())

        self.var_name = tk.StringVar(value=rule.get("name", ""))
        self.var_type = tk.StringVar(value=rule.get("match_type", "exe"))
        self.var_pattern = tk.StringVar(value=rule.get("pattern", ""))
        self.var_profile = tk.StringVar(value=rule.get("profile_ref") or (profiles[0] if profiles else ""))
        self.var_strategy = tk.StringVar(value=rule.get("strategy_ref") or "(跟随全局)")
        self.var_ime = tk.StringVar(value=rule.get("ime_policy", "disable"))
        self.var_fg = tk.BooleanVar(value=bool(rule.get("require_foreground", True)))
        self.var_enabled = tk.BooleanVar(value=bool(rule.get("enabled", True)))

        rows = [
            ("规则名称", tk.Entry(body, textvariable=self.var_name, font=("Microsoft YaHei UI", 10))),
            (
                "匹配方式",
                ttk.Combobox(
                    body, textvariable=self.var_type, state="readonly",
                    values=["exe", "title", "class"], width=10,
                ),
            ),
            ("匹配内容", tk.Entry(body, textvariable=self.var_pattern, font=("Consolas", 11))),
            (
                "目标方案",
                ttk.Combobox(body, textvariable=self.var_profile, state="readonly", values=profiles),
            ),
            (
                "发送策略",
                ttk.Combobox(body, textvariable=self.var_strategy, state="readonly", values=strategies),
            ),
            (
                "IME 策略",
                ttk.Combobox(
                    body, textvariable=self.var_ime, state="readonly",
                    values=["disable", "keep"], width=10,
                ),
            ),
        ]
        for i, (label, widget) in enumerate(rows):
            tk.Label(
                body, text=label, bg="#ffffff", fg="#374151", font=("Microsoft YaHei UI", 10)
            ).grid(row=i, column=0, sticky="w", pady=6, padx=(0, 12))
            widget.grid(row=i, column=1, sticky="ew", pady=6, ipady=3)

        checks = tk.Frame(body, bg="#ffffff")
        checks.grid(row=len(rows), column=1, sticky="w", pady=(8, 0))
        ttk.Checkbutton(checks, text="要求窗口在前台", variable=self.var_fg).pack(side="left")
        ttk.Checkbutton(checks, text="启用这条规则", variable=self.var_enabled).pack(side="left", padx=(14, 0))

        tk.Label(
            body,
            text=(
                "exe = 进程名（推荐，如 gta-vc）；title = 窗口标题关键字；class = 窗口类名。\n"
                "IME 选 disable 会临时关闭输入法，避免中文输入拦截按键。\n"
                "列表顺序即优先级：第一条启用的命中规则生效。"
            ),
            bg="#ffffff",
            fg="#6b7280",
            justify="left",
            font=("Microsoft YaHei UI", 9),
        ).grid(row=len(rows) + 1, column=0, columnspan=2, sticky="w", pady=(10, 0))

        btns = tk.Frame(self, bg="#f5f6f8")
        btns.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(btns, text="确定", style="Accent.TButton", command=self._ok).pack(side="right")
        ttk.Button(btns, text="取消", command=self.destroy).pack(side="right", padx=(0, 8))
        self.update_idletasks()
        self.geometry(f"+{master.winfo_rootx() + 80}+{master.winfo_rooty() + 80}")

    def _ok(self):
        strategy = self.var_strategy.get().strip()
        rule = {
            "name": self.var_name.get().strip(),
            "match_type": self.var_type.get().strip() or "exe",
            "pattern": self.var_pattern.get().strip(),
            "profile_ref": self.var_profile.get().strip(),
            "strategy_ref": "" if strategy == "(跟随全局)" else strategy,
            "ime_policy": self.var_ime.get().strip() or "disable",
            "require_foreground": bool(self.var_fg.get()),
            "enabled": bool(self.var_enabled.get()),
        }
        errors = validate_target_rule(rule, self.app.store)
        if errors:
            messagebox.showwarning("规则未通过校验", "\n".join(errors), parent=self)
            return
        self.result = normalize_targets([rule])[0]
        self.destroy()
```

- [ ] **Step 3: 语法与导入检查**

```powershell
python -c "import ast,io; ast.parse(io.open('vc_cheat_typer.py',encoding='utf-8').read()); print('ast ok')"
python -c "import sys; sys.path.insert(0,'.'); import vcct.core as c; print(c.validate_target_rule, c.move_target)"
```

预期：`ast ok`，随后打印两个函数对象。

- [ ] **Step 4: 提交**

```powershell
git add vc_cheat_typer.py
git commit -m "feat(ui): GameRuleDialog 覆盖 targets 全字段并前置校验"
```

---

### Task 4: 「游戏」页改为 targets 主表与工具栏

**Files:**
- Modify: `vc_cheat_typer.py:786-908`（`_page_games` 至 `_del_rule`）
- Modify: `vc_cheat_typer.py:607`（tab 标题）

- [ ] **Step 1: 改 tab 标题**

第 607 行：

```python
        nb.add(self._page_games(nb), text="  目标规则  ")
```

- [ ] **Step 2: 替换页面与增删改方法**

用以下代码替换第 786-908 行（`_page_games` 到 `_del_rule`，含 `_reload_targets_info`、`_migrate_targets`）：

```python
    def _page_games(self, nb):
        frm = self._page(nb)
        ttk.Label(
            frm,
            text="目标窗口在前台且稳定 0.8 秒后，自动切换到规则指定的方案。\n列表顺序即优先级：第一条启用的命中规则生效。",
            style="Muted.TLabel",
            justify="left",
        ).pack(anchor="w", pady=(0, 8))

        wrap = tk.Frame(frm, bg=C["panel"], highlightthickness=1, highlightbackground=C["line"])
        wrap.pack(fill="both", expand=True)
        cols = ("enabled", "name", "match", "pattern", "profile", "strategy", "ime", "fg")
        self.games_tree = ttk.Treeview(wrap, columns=cols, show="headings", height=8)
        for key, (text, width, anchor) in {
            "enabled": ("启用", 46, "center"),
            "name": ("规则名称", 110, "w"),
            "match": ("方式", 56, "center"),
            "pattern": ("匹配内容", 130, "w"),
            "profile": ("目标方案", 96, "w"),
            "strategy": ("发送策略", 100, "w"),
            "ime": ("IME", 56, "center"),
            "fg": ("前台", 50, "center"),
        }.items():
            self.games_tree.heading(key, text=text)
            self.games_tree.column(key, width=width, anchor=anchor)
        vsb = ttk.Scrollbar(wrap, orient="vertical", command=self.games_tree.yview)
        self.games_tree.configure(yscrollcommand=vsb.set)
        self.games_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.games_tree.bind("<Double-1>", lambda e: self._edit_rule())

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="添加", command=self._add_rule).pack(side="left")
        ttk.Button(btns, text="编辑", command=self._edit_rule).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="上移", command=lambda: self._move_rule(-1)).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="下移", command=lambda: self._move_rule(1)).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="删除", command=self._del_rule).pack(side="left", padx=(6, 0))
        ttk.Button(btns, text="从 games 迁移", command=self._migrate_targets).pack(side="right")

        tbox = ttk.LabelFrame(frm, text=" 匹配测试 ", padding=10)
        tbox.pack(fill="x", pady=(10, 0))
        row = ttk.Frame(tbox)
        row.pack(fill="x")
        ttk.Label(row, text="exe").pack(side="left")
        self.var_test_exe = tk.StringVar()
        tk.Entry(row, textvariable=self.var_test_exe, width=16, font=("Consolas", 10)).pack(
            side="left", padx=(6, 12)
        )
        ttk.Label(row, text="标题").pack(side="left")
        self.var_test_title = tk.StringVar()
        tk.Entry(row, textvariable=self.var_test_title, width=22, font=("Microsoft YaHei UI", 10)).pack(
            side="left", padx=(6, 12)
        )
        ttk.Button(row, text="测试", command=self._test_match).pack(side="left")
        self.lbl_test = ttk.Label(tbox, text="输入 exe 或窗口标题后点「测试」", style="Muted.TLabel", justify="left")
        self.lbl_test.pack(anchor="w", pady=(8, 0))

        self._reload_games()
        return frm

    def _save_targets(self, targets):
        self.app.store["targets"] = normalize_targets(targets)
        self.app.persist()
        self._reload_games()

    def _reload_games(self):
        self.games_tree.delete(*self.games_tree.get_children())
        for i, t in enumerate(self.app.store.get("targets") or []):
            self.games_tree.insert(
                "",
                "end",
                iid=str(i),
                values=(
                    "✔" if t.get("enabled") else "—",
                    t.get("name", ""),
                    t.get("match_type", "exe"),
                    t.get("pattern", ""),
                    t.get("profile_ref", ""),
                    t.get("strategy_ref") or "(跟随全局)",
                    t.get("ime_policy", "disable"),
                    "需要" if t.get("require_foreground") else "不限",
                ),
            )

    def _add_rule(self):
        dlg = GameRuleDialog(self, self.app, None)
        self.wait_window(dlg)
        if dlg.result:
            targets = list(self.app.store.get("targets") or [])
            targets.append(dlg.result)
            self._save_targets(targets)
            self.app.log(f"已添加目标规则「{dlg.result['name']}」。", "ok")

    def _edit_rule(self):
        sel = self.games_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        targets = list(self.app.store.get("targets") or [])
        if idx >= len(targets):
            return
        dlg = GameRuleDialog(self, self.app, targets[idx])
        self.wait_window(dlg)
        if dlg.result:
            targets[idx] = dlg.result
            self._save_targets(targets)

    def _del_rule(self):
        sel = self.games_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        targets = list(self.app.store.get("targets") or [])
        if idx >= len(targets):
            return
        name = targets[idx].get("name", "")
        if not messagebox.askyesno("删除规则", f"确定删除目标规则「{name}」？", parent=self):
            return
        targets.pop(idx)
        self._save_targets(targets)
        self.app.log(f"已删除目标规则「{name}」。", "info")

    def _move_rule(self, delta):
        sel = self.games_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        targets = list(self.app.store.get("targets") or [])
        moved = move_target(targets, idx, delta)
        if moved == targets:
            return
        self._save_targets(moved)
        new_idx = str(idx + delta)
        self.games_tree.selection_set(new_idx)
        self.games_tree.see(new_idx)

    def _test_match(self):
        targets = self.app.store.get("targets") or []
        if not targets:
            self.lbl_test.configure(text="当前没有目标规则")
            return
        hit = evaluate_targets(
            targets,
            title=self.var_test_title.get().strip(),
            exe=self.var_test_exe.get().strip(),
        )
        if not hit:
            self.lbl_test.configure(text="未命中任何规则（将沿用当前方案）")
            return
        resolved = resolve_target(hit, self.app.store)
        index = targets.index(hit) + 1
        profile = resolved["profile"] or "(沿用当前方案)"
        strategy = resolved["strategy"] or "(跟随全局)"
        self.lbl_test.configure(
            text=f"命中 #{index} {hit['name']}（{hit['match_type']}:{hit['pattern']}）→ 方案 {profile} / 策略 {strategy}"
        )

    def _migrate_targets(self):
        app = self.app
        converted = targets_from_games(app.store.get("games") or [])
        if not converted:
            messagebox.showinfo("没有可迁移的规则", "配置里没有 games 规则。", parent=self)
            return
        existing = list(app.store.get("targets") or [])
        names = {t["name"] for t in existing}
        added = [t for t in converted if t["name"] not in names]
        if not added:
            messagebox.showinfo("无需迁移", "这些 games 规则都已存在对应的目标规则。", parent=self)
            return
        self._save_targets(existing + added)
        app.log(f"已迁移 {len(added)} 条 games 规则到目标规则。", "ok")
```

- [ ] **Step 3: 语法检查**

```powershell
python -c "import ast,io; ast.parse(io.open('vc_cheat_typer.py',encoding='utf-8').read()); print('ast ok')"
```

预期：`ast ok`。

- [ ] **Step 4: 提交**

```powershell
git add vc_cheat_typer.py
git commit -m "feat(ui): 目标规则页编辑 targets，支持排序与匹配测试"
```

---

### Task 5: 文档同步

**Files:**
- Modify: `README.md:35`、`README.md:177`

- [ ] **Step 1: 更新 README 功能条目**

第 35 行原文：

```
- 按游戏自动切方案（1.8）：配置「游戏规则表」（按进程名或标题匹配），游戏窗口到前台 0.8 秒后自动切换到对应方案（发送中绝不切换）
```

改为：

```
- 目标规则页（2.3）：设置 → 目标规则直接编辑 targets（exe / title / class 匹配 + 方案 + 发送策略 + IME + 前台要求），列表顺序即优先级，内置匹配测试；旧 games 规则可一键迁移
```

第 177 行 2.0-C 末尾的「设置 → 游戏 可一键从 games 生成 targets」改为「设置 → 目标规则 可视化编辑 targets，旧 games 规则可一键迁移」。

- [ ] **Step 2: 检查 PACK-FORMAT 是否需要改**

```powershell
Select-String -Path docs\PACK-FORMAT.md -Pattern "targets|ime_policy"
```

若输出为空，说明该文档尚未描述 targets，**跳过**，不新增章节（避免文档重复）。

- [ ] **Step 3: 提交**

```powershell
git add README.md
git commit -m "docs(2.3): 同步目标规则页说明"
```

---

### Task 6: 全量验证

- [ ] **Step 1: 单测**

```powershell
python -m unittest discover -s tests
```

预期：`OK`，条数 ≥ 253 + 新增 11。

- [ ] **Step 2: ruff**

```powershell
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

预期：`All checks passed!` / `N files already formatted`。

- [ ] **Step 3: 手工冒烟（需桌面）**

```powershell
python vc_cheat_typer.py
```

检查：目标规则页显示 targets 表；添加一条 `exe:gta-vc` 规则；上移/下移改变顺序；匹配测试输入 `gta-vc` 命中；重启程序后规则仍在。

---

### Task 7: 版本与发布（功能验证通过后）

- [ ] **Step 1: 版本号 2.3.0**

改 `vcct/const.py` 的 `APP_VER`、`pyproject.toml` 的 `version`、`uv.lock` 中本地包版本、`tests/test_v2_2.py::test_version_aligned` 的期望值。

- [ ] **Step 2: 验证并提交**

```powershell
python -m unittest discover -s tests
git add -A
git commit -m "chore(release): v2.3.0"
```

- [ ] **Step 3: 构建与发布**

```powershell
.\build.ps1 -OneDir
```

产物验证与 release 流程沿用 v2.2.1 的验收清单。
