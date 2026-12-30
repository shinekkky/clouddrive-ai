# 智能整理策略

## 1. 能力矩阵
| 能力 | Round 1 | 策略 |
| --- | --- | --- |
| 文件自动分类 | ✅ 规则基线 | 扩展名/MIME → 类型 → 建议归档文件夹 |
| 自动标签 | ⬜ 待实现 | 文件名+内容 → LLM/分类器生成语义标签 |
| 文件摘要 | ⬜ 待实现 | 内容块 → LLM 摘要 |
| 重复文件检测 | ✅ 内容哈希 | SHA-256 相同即重复（精确去重） |
| 文件夹整理建议 | ✅ 规则分类落盘 | 分类结果映射到归档文件夹 |
| 批量预览/确认/撤销 | ✅ | 建议→勾选→应用→`organization_operations` 记录可撤销 |

## 2. 分类策略（当前基线）
1. `infer_file_type(mime, filename)`：优先 MIME，回退扩展名。
2. 映射到归档类别：Documents / Spreadsheets / Presentations / Images / PDFs / Videos / Audio / Archives / Others。
3. 置信度：MIME 来源 0.9，扩展名来源 0.7。
4. 记录到 `classification_results`，`model_version` 标记 `rule:mime` / `rule:extension`。

## 3. 去重策略
- 分组键 `(checksum, size)`，非空 checksum 且 size>0 参与。
- 保留最早文件，其余建议移入回收站（可撤销恢复）。
- 未来升级：感知哈希（图片）、语义近重复（向量相似度阈值）。

## 4. 可信与可撤销
- 所有批量操作先"建议预览"，用户确认后才执行。
- 每次应用写 `organization_operations`（含 `targets` + `payload` + 前值），支持撤销回滚（分类→移回原文件夹；去重→恢复状态）。
- 指标：建议接受率、人工修正率、撤销率、分类准确率。

## 5. 后续模型升级路径
- 分类：规则 → 轻量分类模型 → 多标签 LLM。
- 标签：从内容块提取，`source=ai` + `confidence`，人工可修正（修正率即质量信号）。
- 摘要：分层（文件级/文件夹级），绑定块来源以便定位原文。
