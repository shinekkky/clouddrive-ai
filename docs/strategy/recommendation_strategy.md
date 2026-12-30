# 智能推荐策略

## 1. 能力矩阵
| 能力 | Round 1 | 策略 |
| --- | --- | --- |
| 最近使用推荐 | ✅ 已实现 | 按 `last_accessed_at` 倒序；无访问记录时回退"最近上传"（诚实标注） |
| 相似文件推荐 | ⬜ 待实现 | 内容向量相似度（Embedding 后） |
| 关联文件推荐 | ⬜ 待实现 | 共访问/共现关系（行为图） |
| 基于近期行为的推荐 | ⬜ 待实现 | 会话序列模型 |
| 多样性控制 | ✅ MMR 贪心 | 按类别惩罚重复曝光 |
| 推荐反馈/隐藏 | ✅ 已实现 | `user_feedback` + `user_events`，隐藏后不再展示 |

## 2. 候选生成 → 排序 → 重排
```
候选生成(recall)       排序(score)        重排(diversity)
recent ✅ / similar ⬜   score = 1/(rank+1)  MMR: (1-w)*score - w*同类相似度
related ⬜ / behavioral ⬜
```

## 3. 多样性控制（当前实现）
- `rank_diverse(items, limit, diversity_weight=0.3)`：贪心 MMR，`sim=1.0` 当类别相同。
- 作用：避免首页连续推荐同一类型文件，控制重复曝光。

## 4. 反馈闭环
- 推荐写入 `recommendations` 表；反馈写入 `user_feedback`（`feedback_type=recommendation`）。
- `hidden`：记录后下次推荐排除该文件。
- 指标：CTR、Recall@K、NDCG@K、覆盖率、多样性、重复曝光率。

## 5. 冷启动
- 新用户无行为：回退最近上传（已实现）。
- 有行为：最近使用 → 相似/关联（下一轮）。
