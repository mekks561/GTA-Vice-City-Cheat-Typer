# v2.3 目标规则可视化编辑器 — 设计

- 版本：v2.3（第一阶段）
- 日期：2026-12-04
- 状态：设计已确认，待实现
- 前置：v2.2.1 已发布，验收闭环

## 1. 背景与问题

当前「游戏」页编辑的是 `store["games"]`，而运行时自动切换读取的是 `store["targets"]`
（`vc_cheat_typer.py` 的 target 轮询循环），两者同时存在且 `targets` 优先。
结果是：用户在界面上新增的规则可能不生效，界面对真实行为没有表达能力。

同时 `GameRuleDialog` 只覆盖 `exe` / `title` 两种匹配与「目标方案」一个字段，
无法表达 v2.0 引入的 `class` 匹配、`strategy_ref`、`ime_policy`、`require_foreground`。
这些字段目前只能通过手写 JSON 或 CLI 使用。

## 2. 目标与非目标

### 目标

1. 「游戏」页升级为「目标规则」页，主表直接编辑 `store["targets"]`，建立单一真相。
2. 改造 `GameRuleDialog`，覆盖 targets 全部字段，并在保存前做字段级校验。
3. 列表顺序即优先级，提供上移 / 下移。
4. 提供「匹配测试」：输入 exe / 窗口标题，显示命中的规则及解析出的方案与策略。
5. `store["games"]` 保留不删，只保留一个「从 games 迁移」按钮。

### 非目标（YAGNI）

- 策略编辑器（v2.3 第二阶段，复用同一套表单控件）
- 拖拽排序（上下移按钮足够）
- 目标规则的界面导入导出（CLI 已有 `target export/import/validate`）
- 多语言（沿用现有中文文案）
- Nova 内嵌页面容器

## 3. 数据契约

单一定义来源：`vcct/core/targets.py` 的 `normalize_targets()`。
UI 不得自行定义默认值或范围，所有写入路径都必须经过该函数。

| 字段 | 类型 / 取值 | 规则 |
| --- | --- | --- |
| `name` | str | 为空时回退为 `pattern` |
| `match_type` | `exe` / `title` / `class` | 必选，非法值归一化为 `exe` |
| `pattern` | str | 必填，非空 |
| `require_foreground` | bool | 默认 `False` |
| `ime_policy` | `disable` / `auto` / `cn` / `en` | 非法值归一化为默认 |
| `strategy_ref` | str | 空 = 跟随全局；非空必须在 `store["strategies"]` 中存在 |
| `profile_ref` | str | 必须存在于 `store["profiles"]` |
| `enabled` | bool | 默认 `True` |

优先级语义：`evaluate_targets()` 按列表顺序返回第一条 `enabled` 且命中的规则。
UI 只负责调整顺序，不改变判定逻辑。

## 4. 界面结构

页面标题由「游戏」改为「目标规则」，替换 `SettingsDialog._page_games` 的内容。

- 主表（Treeview）列：启用 / 名称 / 匹配方式 / 内容 / 目标方案 / 发送策略 / IME / 前台要求
- 工具栏：添加、编辑、上移、下移、删除、从 games 迁移
- 编辑弹窗（改造后的 `GameRuleDialog`）：
  - 名称 Entry
  - 匹配方式 Combobox（exe / title / class）
  - 匹配内容 Entry（等宽字体）
  - 目标方案 Combobox（`store["profiles"]` 的 name）
  - 发送策略 Combobox（`(跟随全局)` + `store["strategies"]` 的键）
  - IME 策略 Combobox（disable / auto / cn / en）
  - 前台要求 Checkbutton
  - 启用 Checkbutton
  - 匹配方式帮助文案（class 需填窗口类名，可用诊断包或 Spy 工具获取）
- 匹配测试区：exe 输入框、标题输入框、测试按钮、结果标签

结果标签文案：

- 命中：`命中 #<序号> <名称>（<匹配方式>:<内容>）→ 方案 <profile> / 策略 <strategy 或 跟随全局>`
- 未命中：`未命中任何规则（将回退到当前方案）`
- 无规则：`当前没有目标规则`

## 5. 数据流

写路径（增删改、排序、迁移）：

1. 读取 `store["targets"]` 副本
2. 修改副本
3. `store["targets"] = normalize_targets(副本)`
4. `app.persist()`
5. 刷新 Treeview 与「当前 N 条规则」提示

读路径：运行时轮询循环每轮重新读取 `store["targets"]`，因此保存后立即生效，无需重启。

`profile_ref` 指向的方案被删除时，`resolve_target()` 已有回退逻辑，不会崩溃。

## 6. 错误处理

新增纯函数 `validate_target_rule(rule, store)` 与 `move_item(items, index, delta)`，
均放在 `vcct/core/targets.py`（不依赖 Tk），并由 `vcct/core/__init__.py` 导出。

`validate_target_rule` 返回错误文案列表（空列表表示通过）：

- `pattern` 为空 → 「请填写匹配内容」
- `profile_ref` 不在 `store["profiles"]` → 「目标方案不存在」
- `strategy_ref` 非空且不在 `store["strategies"]` → 「发送策略不存在」
- `match_type` 非法 → 「匹配方式无效」

校验失败时阻断保存并用 `messagebox.showwarning` 提示，弹窗不关闭、已填内容保留。

删除操作使用 `messagebox.askyesno` 二次确认。
`name` 允许重复（targets 是 list，用索引定位）。

## 7. 测试策略

只测纯函数，不写 Tk 交互测试（沿用项目现状）。

新增 `tests/test_target_editor.py`：

1. `validate_target_rule`：缺 pattern、方案不存在、策略不存在、合法规则
2. 排序：`move_item()` 上移/下移/边界不动
3. 匹配测试：给定规则列表 + exe/title，结果与 `evaluate_targets()` 一致
4. 归一化：UI 组装的规则经 `normalize_targets` 后字段完整

验证命令：

```powershell
python -m unittest discover -s tests
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

## 8. 验收标准

- 「目标规则」页展示 `targets` 而非 `games`，增删改排序后立即写盘
- 编辑弹窗覆盖全部 8 个字段，非法输入被阻断并给出明确提示
- 匹配测试对命中 / 未命中 / 无规则三种情况输出正确
- 「从 games 迁移」按名称去重，不产生重复规则
- 253 条既有测试全绿，新增测试全绿，ruff 无告警
- 配置文件版本仍为 v3，`games` 字段保留

## 9. 风险与回退

| 风险 | 处理 |
| --- | --- |
| 老用户仍依赖 games 页 | games 数据不删；迁移按钮入口保留 |
| 写盘频率过高 | 复用现有 `persist()` 去抖（300ms） |
| `class` 匹配用户不会用 | 弹窗内附帮助文案，不引导默认使用 |
| 回退 | 页面代码集中在 `_page_games` 与 `GameRuleDialog`，可整体回退 |

## 10. 交付拆分

1. core：`validate_target_rule` + `move_item` 纯函数 + 单测
2. UI：改造 `GameRuleDialog` 覆盖全字段
3. UI：`_page_games` 改为 targets 主表 + 工具栏 + 匹配测试区
4. 文档：README / PACK-FORMAT 相关段落同步
5. 发布：`APP_VER` → 2.3.0，构建、验收、tag、release

策略编辑器为第二阶段，本 spec 不覆盖。
