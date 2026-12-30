# 数据库迁移（Alembic）

## 机制
使用 Alembic 管理 Schema，替代 `create_all` 的不可靠增量。配置在 `alembic.ini` + `backend/migrations/`，`env.py` 读取 `backend.core.config.settings.database_url` 与 `Base.metadata`。

## 迁移链
| 版本 | 内容 |
| --- | --- |
| `34e2df40b916` | 初始 Schema（除 `evaluation_runs` 外的全部表） |
| `0002add_eval` | 新增 `evaluation_runs` 表 |

## 命令（从仓库根目录执行）

```bash
# 升级到最新
.venv/Scripts/python.exe -m alembic -c alembic.ini upgrade head

# 生成新迁移（修改 models 后）
.venv/Scripts/python.exe -m alembic -c alembic.ini revision --autogenerate -m "描述"

# 回滚一步
.venv/Scripts/python.exe -m alembic -c alembic.ini downgrade -1

# 查看当前版本
.venv/Scripts/python.exe -m alembic -c alembic.ini current
```

`DATABASE_URL` 通过环境变量注入（`env.py` 读 settings）。

## 已有旧库的基线升级（安全方案）
若已有数据库是早前用 `create_all` 创建、缺少 `alembic_version` 表，且其结构已与当前 models 一致，可将其标记为当前版本而不重建：

```bash
.venv/Scripts/python.exe -m alembic -c alembic.ini stamp head
```

**适用条件**：旧库结构已经包含当前 models 的全部表/列（即代码升级前最后一次 `create_all` 之后无 schema 变化）。`stamp` 只写入版本号、不改数据、不删表。

> 若旧库结构确实落后（缺少新列/新表），应逐版本 `upgrade`（`0001 → 0002`），而不是 stamp。

## 数据保留验证
`tests/test_migration.py` 验证：
1. 用旧版本 Schema（`0001`）建库并写入 users/files/folders/file_chunks/search_logs/assistant 会话/整理操作数据。
2. `upgrade head`（新增 evaluation_runs）。
3. 校验旧数据完整可读、新表存在、版本号正确（`0002add_eval`）。

不通过删除旧库绕过迁移问题。
