# 产品指标口径

> 统一计算口径；无真实行为时返回 `None`（前端显示「—」），**不得用 Seed 数据伪造转化率**。

## 事件（统一命名）
`analytics/event_tracking/tracker.py` 定义；写入 `user_events`（含 event_id/user_id/timestamp/session_id/业务对象 ID）。

| 事件 | 触发 |
| --- | --- |
| `search_performed` / `search_submitted` | 执行搜索 |
| `search_result_clicked` | 点击搜索结果 |
| `file_opened` / `file_previewed` / `file_downloaded` | 打开/预览/下载文件 |
| `file.classification.generated / accepted / rejected` | 分类生成/接受/拒绝 |
| `file.tag.generated` | 标签生成 |
| `file.duplicate.detected` / `file.similarity.detected` | 重复/相似识别 |
| `organization.action.executed / undone` | 整理执行/撤销 |
| `assistant.question.submitted / answer.generated / answer.refused` | 助手提问/回答/拒答 |
| `assistant.citation.clicked` | 点击引用 |
| `file_summary_generated` / `file_comparison_completed` | 摘要/对比完成 |

## 指标口径
- **搜索后文件打开率** = `file_opened` 次数 / `search_performed` 次数
- **搜索结果点击率** = `search_result_clicked` / `search_performed`
- **搜索零结果率** = `search_logs.zero_result=true` 数 / 总搜索数
- **平均搜索响应时间** = `avg(search_logs.latency_ms)`
- **分类建议采纳率** = `file.classification.accepted` / `generated`
- **整理建议采纳率** = `organization.action.executed` / (`executed` + `rejected`)
- **整理撤销率** = `organization.action.undone` / `executed`
- **助手有效回答率** = `assistant.answer.generated` / `question.submitted`
- **助手拒答率** = `assistant.answer.refused` / `question.submitted`
- **引用点击率** = `assistant.citation.clicked` / `answer.generated`（有引用的回答）

## 规则
- 重复上报去重：同一操作只发一次事件；同名事件按业务对象幂等处理。
- 分母为 0 时指标为 `None`（样本不足），不显示 0%/100%。
- 离线 Benchmark/Evaluation 结果与在线行为指标分开展示，不互相包装。

实现：`backend/services/analytics_service.py::product_metrics` / `ai_metrics`。
