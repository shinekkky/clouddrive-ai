# AI 效果评估体系

> 区分三种数据：**人工标注数据**（Ground Truth）、**离线评估结果**（Benchmark/Eval）、**真实用户行为数据**（Analytics）。三者不可混同，离线结果不代表线上 A/B 结论。

## 1. AI 文件助手评估集
- 位置：`evaluation/assistant/dataset.py`（**63 条人工标注问题**，`DATASET_VERSION=1.0`）。
- 每样本含：`case_id / query / relevant_file_ids / expected_answer / expected_citations / scenario_type / difficulty / allow_refusal / reviewed`。
- 场景覆盖：单文件事实问答、多文件综合、内容定位、数字/日期/实体提取、摘要、差异比较、相似模糊表达、无相关文件拒答、检索不足拒答、引用一致性。
- Ground Truth 由作者基于 `benchmark/corpus.py` 语料人工撰写与审核（非 LLM 自评）。

## 2. 助手评估指标
| 指标 | 计算方式 | 自动化 |
| --- | --- | --- |
| Retrieval Recall@K | 相关文件进入前 K 的比例 | ✅ 自动 |
| Correct Refusal Rate | 应拒答且确实拒答 / 应拒答总数 | ✅ 自动 |
| False Refusal Rate | 应回答却拒答 / 应回答总数 | ✅ 自动 |
| Citation Precision | 引用中真正支持回答的比例（与 expected_citations 比对） | ✅ 自动 |
| Citation Coverage | 应引用的关键来源被实际引用的比例 | ✅ 自动 |
| Answer Accuracy | 与参考答案一致性（LLM 判断，非字符串匹配） | ⚠️ LLM judge + 可人工复核 |

## 3. AI 分类评估集
- 位置：`evaluation/classification/dataset.py`（**24 份文件人工标注** (category, subcategory)）。
- 指标：Accuracy、Precision/Recall/F1（每类）、Macro-F1、混淆矩阵。
- 同时评测**规则分类 vs LLM 分类**。

## 4. 运行方式
```bash
# CLI（可选，见 evaluation/*/run.py）
python -c "from evaluation.classification import run as r; ..."

# 或通过 API（会写入历史记录 evaluation_runs）
POST /api/evaluation/assistant/run
POST /api/evaluation/classification/run
GET  /api/evaluation/runs
```
前端在 Analytics 页「AI Evaluation」区域支持一键运行与查看历史（含数据集版本、模型、指标、耗时）。

## 5. 实测结果
见交付报告第 4 节（分类：规则 vs LLM 的 Accuracy/Macro-F1；助手：Recall@5/拒答率/引用精度等）。结果可追溯到 `evaluation_runs.dataset_version + model`。
