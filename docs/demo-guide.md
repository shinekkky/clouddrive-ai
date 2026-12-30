# 演示指南（Demo Guide）

> 全部流程可在真实项目执行，不依赖虚构功能。前提：已启动后端与前端、已配置 LLM（见 README）。

## 环境准备
```bash
# 后端（首次启动自动建库 + 种子 24 份真实文档）
uvicorn backend.main:app --reload --port 8000
# 前端
cd frontend && npm install && npm run dev
# 若使用迁移而非 create_all：
.venv/Scripts/python.exe -m alembic -c alembic.ini upgrade head
```

## 演示路径（11 步）
1. **上传文档**：Files 页「上传」任意 txt/md/docx/xlsx/pptx/pdf（或直接使用内置种子文档）。
2. **解析索引**：上传后文件 `index_status` 变为 `indexed`（解析 + 分块 + Embedding）。
3. **自然语言搜索**：Search 页输入「蛋糕怎么做」或「语义检索」，选择 RRF 策略。
4. **查看命中片段**：结果卡片显示命中片段、来源定位（页码/工作表）、相关性解释、耗时。
5. **AI 助手提问**：Assistant 页提问「搜索策略有哪些？」。
6. **查看带引用回答**：回答中含 `[n]` 引用，卡片展示文件名 + 来源位置 + 片段。
7. **总结文件**：Assistant 页「总结我的文件」或调用 `/api/assistant/summary`。
8. **多文件对比**：Assistant 页「⇄ 对比文件」选择 2–5 个文件 → 展示共同点/差异点。
9. **AI 分类/标签/整理建议**：Organization 页「AI 分类全部」查看分类（AI/规则来源）；整理建议页查看分类/重复/版本/归档建议。
10. **接受整理建议**：建议卡片「执行」→ 文件移动/去重，可「撤销」。
11. **Analytics + AI Evaluation**：Analytics 页查看漏斗/策略对比/核心指标；「AI Evaluation」运行助手/分类评估，查看 Recall/拒答率/Macro-F1 与历史记录。

## 验证点
- 无证据拒答：提问「我的银行卡密码」→ 明确拒答、无伪造引用。
- 版本识别：种子含 `项目计划_v1/v2`，Organization「重复·相似·版本」显示版本组（融合文件名+内容相似度+时间）。
- 数据隔离：切换 `X-User-Id` 后看不到他人文件/会话。
