# 事件埋点

> 事件名常量：`analytics/event_tracking/tracker.py`。事件写入 `user_events` 表。

## 1. 事件清单

| 事件名 | 触发时机 | 属性 |
| --- | --- | --- |
| `search_performed` | 每次搜索执行 | query, strategy, result_count |
| `search_result_clicked` | 点击搜索结果 | file_id, search_log_id |
| `search_zero_result` | 零结果 | query |
| `search_feedback` | 搜索反馈 | search_log_id, rating |
| `file_uploaded` / `file_downloaded` / `file_renamed` / `file_deleted` | 文件操作 | file_id（后续补） |
| `org_suggestion_shown` | 整理建议展示 | count |
| `org_suggestion_accepted` | 确认应用 | count |
| `org_undo` | 撤销 | operation_id |
| `recommendation_shown` | 推荐展示 | count |
| `recommendation_clicked` | 点击推荐 | recommendation_id |
| `recommendation_hidden` | 隐藏推荐 | recommendation_id |
| `assistant_query` | 助手提问 | conversation_id |
| `assistant_helpful` | 有用反馈 | conversation_id, message_id |

## 2. 采集方式
- 后端关键动作自动埋点（搜索、推荐、整理、上传等已在 service 层写入）。
- 前端补充交互埋点：`POST /api/events`（已提供，含批处理 `/api/events/batch`）。

## 3. 事件规范
- `event_name` 为 join key，改动需版本化；新增事件先在 `tracker.py` 登记。
- `event_properties` 存 JSON；`page` / `session_id` 可选。
- 事件为 append-only，不修改。

## 4. 数据管道（后续）
采集 → `user_events` → 定时聚合到指标表 → 分析后台展示 / 实验分析。
Round 1：实时聚合已实现，定时聚合与数据仓库留待下一轮。
