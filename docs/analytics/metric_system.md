# 产品指标体系

> 每个指标定义：计算口径 / 数据来源 / 统计周期。计算函数实现于 `analytics/metrics/metrics.py` 与 `evaluation/`。

## 1. 搜索

| 指标 | 计算口径 | 数据来源 | 周期 |
| --- | --- | --- | --- |
| Search Adoption Rate | 有过搜索的用户数 / 活跃用户数 | `search_logs` / `user_events(search_performed)` | 周 |
| Search Success Rate | 有结果搜索数 / 总搜索数（Round 1 以"非零结果"近似） | `search_logs.zero_result` | 周 |
| Zero Result Rate | 零结果搜索数 / 总搜索数 | `search_logs.zero_result` | 周 |
| Search CTR | 点击结果次数 / 搜索次数 | `user_events(search_result_clicked)` / `search_logs` | 周 |
| Search Abandonment Rate | 搜索后无点击退出次数 / 总搜索次数 | 前端埋点（后续） | 周 |
| Mean Reciprocal Rank (MRR) | 首个相关结果排名倒数的均值 | 人工标注 + `search_results.rank_position` | 离线 |
| NDCG@K | 折损累积增益 / 理想增益 | 标注 + 排序快照 | 离线 |
| Search Latency (P95) | 搜索耗时 95 分位 | `search_logs.latency_ms` | 周 |

## 2. 智能整理

| 指标 | 计算口径 | 数据来源 | 周期 |
| --- | --- | --- | --- |
| Suggestion Acceptance Rate | 已接受建议数 / 展示建议数 | `user_events(org_suggestion_accepted/shown)` | 周 |
| Classification Accuracy | 分类正确数 / 分类总数 | 人工标注 vs `classification_results` | 离线 |
| Manual Correction Rate | 被人工修正数 / 已应用数 | `user_events` / 修正反馈（后续） | 周 |
| Undo Rate | 撤销操作数 / 已应用操作数 | `organization_operations.status=undone` | 周 |

## 3. 推荐

| 指标 | 计算口径 | 数据来源 | 周期 |
| --- | --- | --- | --- |
| Recommendation CTR | 推荐点击 / 推荐展示 | `user_events(recommendation_clicked/shown)` | 周 |
| Recall@K | 命中相关数 / 相关总数 | 标注 vs 推荐列表 | 离线 |
| NDCG@K | 推荐排序质量 | 标注 | 离线 |
| Coverage | 被推荐文件去重数 / 文件总数 | `recommendations` / `files` | 周 |
| Diversity | 推荐项两两类别差异率 | `recommendations` + 类别 | 周 |
| Duplicate Exposure Rate | 重复曝光推荐数 / 展示推荐数 | 反馈/埋点（后续） | 周 |

## 4. AI 助手

| 指标 | 计算口径 | 数据来源 | 周期 |
| --- | --- | --- | --- |
| Query Success Rate | 成功回答数 / 提问数 | `assistant_messages(refused=false)` / `user_events(assistant_query)` | 周 |
| Citation Accuracy | 有效引用数 / 总引用数 | 引用校验（`evaluation/rag`） | 离线 |
| Answer Faithfulness | 陈述被证据支持的比例 | LLM judge（待实现） | 离线 |
| User Helpful Rate | 有帮助反馈 / 总反馈 | `user_events(assistant_helpful)` | 周 |

## 5. 系统保障

| 指标 | 计算口径 | 数据来源 | 周期 |
| --- | --- | --- | --- |
| API P95 Latency | 接口耗时 95 分位 | 中间件/网关（后续） | 周 |
| File Parsing Failure Rate | 解析失败 / 解析任务总数 | `parse_tasks.status=failed` | 周 |
| Indexing Failure Rate | 索引失败 / 索引文件数 | `files.index_status=failed` | 周 |
| Model Cost | 模型调用费用 | 计费（后续） | 月 |
| Service Availability | 可用时长 / 总时长 | 监控（后续） | 月 |

## 6. 指标落库与展示
- 事件口径指标：`analytics_service` 对 `user_events` 实时聚合（已实现 overview/漏斗）。
- 质量指标（MRR/NDCG/Recall）：离线评测（`evaluation/` 已实现函数，标注数据下一轮接入）。
