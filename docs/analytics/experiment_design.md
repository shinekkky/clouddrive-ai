# 实验设计（A/B 测试）

## 1. 现状（Round 1）
- 已实现：确定性哈希分桶 `analytics/experiments/experiment.py::assign_variant`。
- 数据模型：`experiments`（变体 JSON、目标指标）、`experiment_events`（变体级事件）。
- 未实现：实验创建/启动/停止的全流程 API、自动分流与结果显著性分析。

## 2. 分流机制
- `assign_variant(experiment_id, user_id, variants)`：MD5(experiment:user) 取前 8 位十六进制 mod 变体数，保证同一用户稳定落入同一桶。

## 3. 典型实验（后续接入）
| 实验 | 变体 | 目标指标 |
| --- | --- | --- |
| 检索策略 | BM25 vs Hybrid | CTR / MRR / NDCG@K |
| 重排序 | 无重排 vs Reranker | CTR / 零结果率 |
| 推荐多样性 | w=0.1 vs w=0.3 | CTR / 多样性 / 重复曝光率 |
| AI 助手提示词 | A/B 提示词 | 有用率 / 引用准确率 |

## 4. 分析框架（后续）
- 分流 → 埋点带 `experiment_id + variant` → 聚合 `experiment_events` → 显著性检验（如 t 检验/卡方）。
- 入口：Analytics 后台"实验管理"（占位，下一轮实现）。

## 5. 护栏
- 实验与指标声明分离；数据安全（不做伤害性实验）；可随时停止。
