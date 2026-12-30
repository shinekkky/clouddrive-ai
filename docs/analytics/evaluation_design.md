# 搜索评测设计（Evaluation Design）

## 1. 目标
通过可复现的离线 Benchmark 客观比较搜索策略，为策略选型提供量化依据。**离线评测与在线用户行为数据严格区分**，不互相伪装。

## 2. 数据集
- 位置：`benchmark/dataset.py`（查询） + `benchmark/corpus.py`（语料）。
- 规模：**155 条 Query**，18 篇文档（txt/md/docx/xlsx/pptx/pdf）。
- 覆盖：中文/英文、文件名、专业词、自然语言、同义词、组合筛选、无结果查询。
- 相关性等级 0–3（3 高度相关 / 2 部分相关 / 1 弱相关 / 0 不相关）。
- **标注方式**：由数据集作者基于自撰语料人工标注（非 LLM 生成后自评）。

## 3. 评测流程
```
语料渲染(真实文件) → 解析(真实 parser) → 分块 → Embedding(真实 BGE)
  → 每个策略 × 每条 Query → 文件级排序 → 计算指标 → 报告
```

- 复用 `retrieval/pipeline.py::retrieve`（与后端同一代码路径，无平行系统）。
- 组合筛选查询经 `query_understanding.parse_query` 施加文件类型过滤。

## 4. 指标
| 指标 | 定义 |
| --- | --- |
| Recall@5 / Recall@10 | 前 K 命中相关文件数 / 相关文件总数 |
| Precision@10 | 前 10 相关比例 |
| MRR | 首个相关结果排名倒数的均值 |
| NDCG@5 / NDCG@10 | 折损累积增益（分级 0–3，gain=2^g−1） |
| Zero Result Rate | 无结果查询占比 |
| 平均 / P95 耗时 | 端到端检索耗时分位 |

实现：`benchmark/metrics.py`。

## 5. 可复现命令
```bash
python -m benchmark.run --output benchmark/reports/latest.md
python -m benchmark.run --strategy bm25,rrf --output /tmp/partial.md
```

每次运行记录：数据集版本、模型版本、参数配置、执行时间、各策略指标、失败查询、典型错误案例。输出 Markdown + JSON。

## 6. 结果解读
- 报告见 `benchmark/reports/latest.md`。
- 不预设某策略更优；以实测为准。当前结论：RRF 综合最优，向量零结果率最低，交叉编码器重排在 CPU 上延迟高且未在本数据集超 RRF（详见策略文档）。
- 失败查询用于定位：同义词缺失、文件名-only 命中在重排下的损失、专业词未覆盖等。

## 7. 与在线数据的边界
- 离线 Benchmark：策略质量（Recall/NDCG/MRR）。
- 在线分析：`/api/analytics/*` 的用户行为（CTR、成功率、耗时、反馈）。
- 二者口径不同，报告中明确标注，不把离线结果冒充 A/B 实验结论。
