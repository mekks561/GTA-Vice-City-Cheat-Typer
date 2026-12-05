# v2.3 具名策略可视化编辑器 设计

**日期：** 2026-12-05
**状态：** 已确认
**范围：** 设置窗新增「发送策略」tab，可视化编辑 `store["strategies"]`

---

## 1. 背景

`store["strategies"]` 是 `name → spec` 的具名发送策略表（v2.0 引入），供：

- `targets[].strategy_ref` 引用（目标规则）
- `cheat["strategy_ref"]` 引用（单条秘籍）

目前**没有任何界面入口**：新增策略只能靠 `python -m vcct.cli strategy import` 或手写配置文件；规则弹窗里的下拉只能看到已有键。用户无法感知策略参数的实际效果，也无法安全地改名或删除。

## 2. 目标

1. 在设置窗内提供策略的增删改查，与「目标规则」tab 相邻
2. 让参数效果可量化：用现成 `describe_plan()` 做发送预演
3. 保证引用完整性：改名同步引用、删除前提示并清理引用

## 3. 数据契约

单一真相是 `vcct/core/strategy.py`，UI 不重新定义规则。

| 字段 | 类型 | 范围 | 空值语义 |
| --- | --- | --- | --- |
| `kind` | str | `fixed` / `adaptive` / `burst` | 非法回落 `fixed` |
| `interval_ms` | int \| None | 10–300 | `None` = 跟随全局间隔 |
| `hold_ms` | int \| None | 0–200 | `None` = 跟随全局按住时长 |
| `pre_delay_ms` | int \| None | 0–2000 | `None` = 跟随全局前置延迟 |
| `retries` | int | 0–3 | 仅 `kind == "adaptive"` 有意义 |

约束：

- 名称即字典键，必须 `strip()` 后非空
- 名称唯一（同一字典内天然唯一，改名时需检查是否与其它项冲突）
- 上限 20 条（`normalize_strategies(limit=20)`）

## 4. 界面

设置窗 tab 顺序：… → 目标规则 → **发送策略**。

### 4.1 主表

| 列 | 内容 |
| --- | --- |
| 名称 | 策略键 |
| 类型 | fixed / adaptive / burst |
| 间隔 | `45` 或 `全局` |
| 按住 | `12` 或 `全局` |
| 前置延迟 | `80` 或 `全局` |
| 重试 | `2`（非 adaptive 显示 `—`） |
| 被引用 | 引用该策略的规则名，逗号分隔；无则 `—` |

### 4.2 工具栏

- `添加` / `编辑` / `删除`
- 右侧预演区：code 输入框（默认 `ASPIRINE`）+ `预演` 按钮 + 结果标签

### 4.3 StrategyDialog

- 名称输入框
- 类型 `ttk.Combobox`（只读）
- 4 个 `ttk.Spinbox`，留空即跟随全局，旁注说明
- `kind != adaptive` 时 `retries` 置灰
- 保存前调用 `validate_strategy_spec`，有错则阻断并提示，窗口不关闭

## 5. 新增纯函数（`vcct/core/strategy.py`）

| 函数 | 签名 | 职责 |
| --- | --- | --- |
| `validate_strategy_spec` | `(name, spec, existing: dict, old_name: str = "") -> list[str]` | 名称空 / 重名 / 数值越界，返回中文错误列表 |
| `rename_strategy_refs` | `(targets: list, old: str, new: str) -> list[dict]` | 把 `targets[].strategy_ref == old` 改为 `new`，返回新列表 |
| `strategy_references` | `(targets: list, name: str) -> list[str]` | 返回引用该策略的规则名 |

全部零 tkinter、零副作用。

## 6. 数据流

**保存（新增 / 编辑）**

```
dialog 收集 → validate_strategy_spec
  → store["strategies"][name] = normalize_strategy(spec)
  → 若改名：targets = rename_strategy_refs(targets, old, new)
  → normalize_strategies / normalize_targets
  → app.persist()
  → 刷新策略表 + 刷新目标规则表（「发送策略」列）
```

**删除**

```
strategy_references(targets, name) 非空 → askyesno 列出引用方
  → 确认：del store["strategies"][name]
  → targets 中该 name 的 strategy_ref 清空为 ""
  → persist + 刷新两个表
```

**预演**

只读，调用 `describe_plan(spec, code, base_interval, base_pre)`，不写盘。

## 7. 错误处理

| 场景 | 行为 |
| --- | --- |
| 名称为空 | 阻断，提示「请填写策略名称」 |
| 名称与其他策略重名 | 阻断，提示冲突名称 |
| 数值越界 | Spinbox 限制范围；越界值经 `normalize_strategy` 夹紧 |
| 非 adaptive 设了 retries | 保存成功，提示「重试仅对 adaptive 生效」 |
| 已达 20 条上限 | 添加按钮提示「最多 20 条策略」 |
| 预演输入为空 | 使用默认 `ASPIRINE` |

## 8. 测试

`tests/test_strategy_editor.py`（纯函数层，不测 Tk）：

1. `validate_strategy_spec` 合法 / 名称空 / 重名 / 改名撞名 / 数值越界
2. `rename_strategy_refs` 正常改写、无匹配时原样返回、旧名不存在
3. `strategy_references` 统计多个引用、无引用返回空
4. 删除清空引用后的数据形态（直接构造 list 验证）

另跑全量 `python -m unittest discover -s tests` 与 `ruff check` / `ruff format --check`。

## 9. 不做

- 单条秘籍级策略覆盖（`cheat["strategy"]` 保留，UI 不做）
- 策略导入导出（CLI 已有 `strategy export/import/validate`）
- 策略模板 / 预设库
- 拖拽排序（字典无序，无排序语义）
