# v2.3 具名策略编辑器 实现计划

> **For agentic workers:** 按 Task 顺序执行，每个 Task 完成后跑该 Task 的验证命令再进入下一个。

**Goal:** 在设置窗新增「发送策略」tab，可视化编辑 `store["strategies"]`，含发送预演、改名同步引用、删除前引用提示。

**Architecture:** 校验与引用操作抽成 `vcct/core/strategy.py` 的纯函数；UI 只收集字段、调用纯函数、写 store 并 persist。表格 + 弹窗的交互与「目标规则」页保持一致。

**Tech Stack:** Python 3.8+ / tkinter / unittest / ruff

**Spec:** `docs/superpowers/specs/2026-12-05-strategy-editor-design.md`

---

## 文件结构

| 文件 | 责任 |
| --- | --- |
| `vcct/core/strategy.py` | 新增 `validate_strategy_spec` / `rename_strategy_refs` / `strategy_references` |
| `vcct/core/__init__.py` | 导出三个新函数 |
| `tests/test_strategy_editor.py` | 新文件，只测纯函数 |
| `vc_cheat_typer.py` | 新增 `StrategyDialog` + `_page_strategies` + tab 注册 |
| `README.md` | 同步「发送策略」页描述 |

---

### Task 1: 策略校验纯函数

**Files:**
- Modify: `vcct/core/strategy.py`（末尾追加）
- Test: `tests/test_strategy_editor.py`（新建）

- [ ] **Step 1: 写失败测试**

```python
# -*- coding: utf-8 -*-
"""v2.3：具名策略编辑器的纯函数测试（不依赖 tkinter）。"""
from __future__ import annotations

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from vcct.core.strategy import (  # noqa: E402
    normalize_strategy,
    rename_strategy_refs,
    strategy_references,
    validate_strategy_spec,
)


class TestValidateStrategySpec(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_strategy_spec("fast", {"kind": "burst"}, {}), [])

    def test_empty_name(self):
        self.assertTrue(validate_strategy_spec("  ", {"kind": "fixed"}, {}))

    def test_duplicate_name(self):
        errs = validate_strategy_spec("fast", {"kind": "fixed"}, {"fast": {}})
        self.assertTrue(any("已存在" in e for e in errs))

    def test_rename_conflict(self):
        errs = validate_strategy_spec("slow", {"kind": "fixed"}, {"slow": {}, "fast": {}}, old_name="fast")
        self.assertTrue(errs)

    def test_rename_to_self_ok(self):
        errs = validate_strategy_spec("fast", {"kind": "fixed"}, {"fast": {}}, old_name="fast")
        self.assertEqual(errs, [])

    def test_out_of_range(self):
        errs = validate_strategy_spec("x", {"interval_ms": 999}, {})
        self.assertTrue(errs)


class TestRenameStrategyRefs(unittest.TestCase):
    def test_rewrites(self):
        targets = [{"name": "a", "strategy_ref": "old"}, {"name": "b", "strategy_ref": "x"}]
        out = rename_strategy_refs(targets, "old", "new")
        self.assertEqual(out[0]["strategy_ref"], "new")
        self.assertEqual(out[1]["strategy_ref"], "x")

    def test_no_match_returns_same(self):
        targets = [{"name": "a", "strategy_ref": "x"}]
        self.assertEqual(rename_strategy_refs(targets, "old", "new"), targets)

    def test_does_not_mutate_input(self):
        targets = [{"name": "a", "strategy_ref": "old"}]
        rename_strategy_refs(targets, "old", "new")
        self.assertEqual(targets[0]["strategy_ref"], "old")


class TestStrategyReferences(unittest.TestCase):
    def test_collects_names(self):
        targets = [{"name": "a", "strategy_ref": "fast"}, {"name": "b", "strategy_ref": "fast"}]
        self.assertEqual(strategy_references(targets, "fast"), ["a", "b"])

    def test_empty(self):
        self.assertEqual(strategy_references([{"name": "a"}], "fast"), [])
```

- [ ] **Step 2: 跑测试确认失败**

```powershell
python -m unittest tests.test_strategy_editor -v
```

预期：`ImportError: cannot import name 'validate_strategy_spec'`

- [ ] **Step 3: 实现三个纯函数**

追加到 `vcct/core/strategy.py`：

```python
def validate_strategy_spec(name, spec, existing, old_name: str = "") -> list[str]:
    """返回错误列表；空列表表示合法（纯函数）。"""
    errs = []
    key = str(name or "").strip()
    if not key:
        errs.append("请填写策略名称")
    elif key in (existing or {}) and key != old_name:
        errs.append(f"策略「{key}」已存在")
    s = normalize_strategy(spec)
    if s["interval_ms"] is not None and not 10 <= s["interval_ms"] <= 300:
        errs.append("间隔需在 10–300 ms")
    if s["hold_ms"] is not None and not 0 <= s["hold_ms"] <= 200:
        errs.append("按住时长需在 0–200 ms")
    if s["pre_delay_ms"] is not None and not 0 <= s["pre_delay_ms"] <= 2000:
        errs.append("前置延迟需在 0–2000 ms")
    if not 0 <= int(s["retries"] or 0) <= 3:
        errs.append("重试次数需在 0–3")
    return errs


def rename_strategy_refs(targets, old: str, new: str) -> list[dict]:
    """把 targets 中引用 old 的 strategy_ref 改写为 new（返回新列表）。"""
    if not old or old == new:
        return list(targets or [])
    out = []
    for item in targets or []:
        if isinstance(item, dict) and item.get("strategy_ref") == old:
            item = dict(item, strategy_ref=new)
        out.append(item)
    return out


def strategy_references(targets, name: str) -> list[str]:
    """返回引用该策略的规则名列表（纯函数）。"""
    if not name:
        return []
    return [
        str(item.get("name") or "")
        for item in targets or []
        if isinstance(item, dict) and item.get("strategy_ref") == name
    ]
```

注意：`normalize_strategy` 会把越界值夹紧到合法区间，因此**必须在夹紧前判断**。上面实现里先 `normalize_strategy` 再判断会导致越界错误永远不产生——实现时改为直接检查原始 `spec` 的数值（`_raw_int` 辅助或 try/except），测试 `test_out_of_range` 必须通过。

- [ ] **Step 4: 跑测试确认通过**

```powershell
python -m unittest tests.test_strategy_editor -v
```

- [ ] **Step 5: 导出**

`vcct/core/__init__.py` 的 `__all__` 与导入中加入三个新函数。

- [ ] **Step 6: 提交**

```powershell
git add vcct/core/strategy.py vcct/core/__init__.py tests/test_strategy_editor.py
git commit -m "feat(core): 策略校验与引用操作纯函数"
```

---

### Task 2: StrategyDialog

**Files:**
- Modify: `vc_cheat_typer.py`（`GameRuleDialog` 之后新增类）

- [ ] **Step 1: 实现弹窗**

字段：名称 Entry、类型 Combobox（fixed/adaptive/burst）、4 个 Spinbox（可留空）、保存/取消。留空 = `None`。

- [ ] **Step 2: 保存校验**

调用 `validate_strategy_spec(name, spec, app.store.get("strategies") or {}, old_name)`；有错 `messagebox.showerror` 并 return，不销毁窗口。

- [ ] **Step 3: 结果**

`self.result = (new_name, normalize_strategy(spec))`，取消为 `None`。

- [ ] **Step 4: 手工验证**

```powershell
python vc_cheat_typer.py
```

打开设置确认弹窗能开、留空不报错、重名报错。

- [ ] **Step 5: 提交**

```powershell
git commit -am "feat(ui): 新增策略编辑弹窗"
```

---

### Task 3: 发送策略页

**Files:**
- Modify: `vc_cheat_typer.py`（新增 `_page_strategies`，在 `SettingsDialog` 中注册 tab）

- [ ] **Step 1: 主表**

列：名称 / 类型 / 间隔 / 按住 / 前置延迟 / 重试 / 被引用。`None` 显示「全局」，非 adaptive 的重试显示「—」。

- [ ] **Step 2: 增删改**

- 添加：`StrategyDialog(None)` → 写入 → persist → 刷新
- 编辑：取选中行 → `StrategyDialog(name)` → 若改名调 `rename_strategy_refs` 并写回 `targets` → persist → 刷新策略表与规则表
- 删除：`strategy_references` 非空先 `askyesno` 列出引用方；确认后删除并把引用清空为 `""`

- [ ] **Step 3: 预演**

code 输入（默认 `ASPIRINE`）+ `预演` 按钮 → `describe_plan(spec, code, int(app.var_delay.get() or 20), 0)` → 标签显示「预计 X.XX 秒 / N 字 / 重试 M 次」。

- [ ] **Step 4: 上限提示**

`len(strategies) >= 20` 时添加按钮 `showinfo`。

- [ ] **Step 5: 手工验证**

打开页面，造 2 条策略，给一条规则绑定，改名确认规则表同步，删除确认有引用提示。

- [ ] **Step 6: 提交**

```powershell
git commit -am "feat(ui): 发送策略可视化编辑页"
```

---

### Task 4: 文档同步

- [ ] README 的界面说明加入「发送策略」页
- [ ] 提交 `docs: 同步发送策略页说明`

---

### Task 5: 全量验证

```powershell
python -m unittest discover -s tests
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
python vc_cheat_typer.py --selftest
```

全部通过后汇报结果，等待人工冒烟。

---

### Task 6: 发版（人工冒烟通过后）

- 版本 2.3.1 → `build.ps1 -OneDir` → tag → GitHub Release
