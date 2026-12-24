# VERSION — v0.9

| 项目 | 内容 |
|---|---|
| 版本号 | v0.9 |
| 日期 | 2026-11-12 |
| 对应 SRS 版本 | V1.5（2026-11-12） |
| 主题 | S9 范围回扩：参数补种、投诉关闭路径、黑名单直接加入/延期、管理员代创建 |
| 状态 | 可运行、可演示；AC 68/68 不变 |
| 端口 | 5009 |
| 入口文件 | `app.py` |
| 数据库 | `data\app.db`（本版独立，全新 seed） |
| 启动命令 | `cd "C:\Users\14407\Desktop\作业\软件工程\智慧自习室\system\v0.9"`<br>`python -m pip install -r requirements.txt`<br>`python app.py` |
| pytest | **99 passed**（`python -m pytest -q`） |
| AC 覆盖 | **68 / 68**（不新增、不改编号） |

## 与上一版本差异

- 复制 v0.8 为独立 v0.9 目录；v0.8 未改动，继续使用 5008。
- TASK-FIX-01：`seed_database` 改为逐项补种缺失 `rule_params`，不覆盖已有值；旧库删 P-10 后重启恢复 28 项。
- TASK-S9-01：新增投诉驳回（待受理→已关闭，ST-25）与投诉人确认关闭（已回复→已关闭，ST-27），均通知并写审计。
- TASK-S9-02：新增管理员直接加入黑名单（ST-20）与延期（ST-21），必填原因/期限，写审计与通知。
- TASK-S9-03：新增管理员代创建预约，复用学生预约校验，记录来源“管理员代创建”、原因与审计；学生端仅见本人预约。
- 新增 `tests/test_sprint9_backlog.py`（16 条），继承 v0.8 的 83 条，共 **99 passed**。
- 不实现：预约修改、用户管理、授权界面、统计导出、外部通知。

## 本版新增接口

| 方法 | 路径 | 角色 | 说明 |
|---|---|---|---|
| POST | `/api/admin/reservations` | 自习室管理员 | 代创建预约，指定学生并填写原因 |
| POST | `/api/admin/complaints/{id}/reject` | 管理员、系统管理员 | 投诉驳回并关闭 |
| POST | `/api/complaints/{id}/confirm` | 学生本人 | 确认反馈并关闭 |
| POST | `/api/admin/blacklists` | 管理员、系统管理员 | 直接加入黑名单 |
| POST | `/api/admin/blacklists/{id}/extend` | 管理员、系统管理员 | 延长黑名单期限 |

## 本版验证

- ADR-06：旧库删 P-10 后重启，参数 27→28；已有 P-01 值保持不变。
- 投诉：待受理→已关闭（驳回）、已回复→已关闭（学生确认），审计与通知均存在。
- 黑名单：直接加入与延期生效，期限按天数计算，审计含前后状态。
- 代创建：学生端仅见本人预约；其他学生不可见。
- 全量：`python -m pytest -q` → **99 passed**。

## 未完成 / 已知限制

- 预约修改、用户管理、授权界面、统计导出、外部通知仍不在本期。
- 压测、恢复演练、真实 SSO 维持演示口径。
- 维护扫描手动入口仍仅自习室管理员；sysadmin 权限沿用 v0.8。

## 验证命令

```powershell
cd "C:\Users\14407\Desktop\作业\软件工程\智慧自习室\system\v0.9"
python -m pytest -q
# 99 passed
python app.py
# http://127.0.0.1:5009
```

改动清单见 `docs/changes-v0.9.md`；接口见 `docs/api.md`；AC 映射见 `docs/AC-mapping.md`。
