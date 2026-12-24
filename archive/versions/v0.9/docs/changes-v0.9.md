# v0.9 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.9 |
| 日期 | 2026-11-12 |
| 基线 | v0.8（保留可运行，端口 5008） |
| SRS | V1.5（2026-11-12） |
| 主题 | S9 范围回扩（TASK-FIX-01、TASK-S9-01—03） |
| 端口 | 5009 |
| 数据库 | `data\app.db`（本版独立） |
| 测试结果 | **99 passed；AC 68/68（不变）** |

## 1. 范围来源

SRS V1.5 将以下能力从“后续扩展”恢复为本期范围：
- FR-03 管理员代创建预约；
- FR-09 ST-25 投诉不成立关闭、ST-27 投诉人确认关闭；
- FR-10 ST-20 管理员直接加入黑名单、ST-21 延期。

旧基线结论不重写；范围变化登记为基线索引 CR-01。

## 2. TASK-FIX-01：rule_params 逐项补种

- `seed_database` 在旧库（已有 users）启动时，不再直接返回，而是逐项检查 `rule_params`。
- 缺失项按 `RULE_PARAM_DEFAULTS` 补入；已有 `param_key` 不覆盖，保留当前值。
- 删除 P-10 后重启：27 → 28；已有 P-01 改为 2 后重启仍为 2。
- 测试：`test_sprint9_backlog.py::test_adr06_seed_replenishes_missing_params_without_overwrite`。

## 3. TASK-S9-01：投诉关闭路径

- 新增 `POST /api/admin/complaints/{id}/reject`：待受理 → 已关闭；`reason` 必填；写入 `handler_id`、`closed_at`、`close_reason`；通知投诉人；审计动作“投诉驳回”。
- 新增 `POST /api/complaints/{id}/confirm`：已回复 → 已关闭；仅投诉人本人；写入 `closed_at`、`close_reason='投诉人确认反馈'`；通知管理员；审计动作“投诉确认关闭”。
- 状态严格按 ST-25/ST-27；重复操作 409。
- 页面：管理端待受理增加“驳回并关闭”；学生端已回复增加“确认反馈并关闭”。

## 4. TASK-S9-02：黑名单直接加入与延期

- 新增 `POST /api/admin/blacklists`：`student_no`、`reason`、`days` 必填；写入来源“管理员”、生效/失效时间；更新账号状态；通知；审计动作“管理员加入黑名单”。
- 新增 `POST /api/admin/blacklists/{id}/extend`：仅“生效中”记录；`reason`、`days` 必填；新失效时间 = max(当前时刻, 原失效时间) + days；审计动作“黑名单延期”。
- 权限：管理员、系统管理员（矩阵第 21 行）。
- 页面：黑名单页增加直接加入表单与延期操作。

## 5. TASK-S9-03：管理员代创建预约

- 新增 `POST /api/admin/reservations`：管理员指定学生，复用学生预约的全部校验（黑名单、上限、时长、开放时间、提前天数、座位冲突）。
- 预约单 `source='管理员代创建'`，`created_by=管理员`，`admin_reason=原因`；写审计“管理员代创建预约”。
- 学生端 `/api/reservations/my` 与 `/reservations` 可见本人被代创建的预约及原因；其他学生不可见。
- 页面：新增 `/admin/proxy-reservation`，含学生学号、座位、日期/时段、原因；导航与管理工作台增加入口。
- 权限：仅自习室管理员（矩阵第 4 行；sysadmin 仍 403）。

## 6. 数据库

- `reservations` 新增 `admin_reason TEXT`。
- 其余表结构不变；v0.9 使用独立新库。

## 7. 测试

新增 `tests/test_sprint9_backlog.py` 16 条：
1. ADR-06 补种且不覆盖。
2. 管理员代创建 + 审计。
3. 代创建仅目标学生可见。
4. 代创建缺原因。
5. 代创建 sysadmin/学生 403。
6. 投诉驳回 + 通知/审计。
7. 投诉驳回缺原因 + sysadmin 可操作。
8. 投诉确认关闭 + 审计。
9. 投诉确认仅本人。
10. 黑名单加入 + 延期。
11. 黑名单缺期限/原因。
12. sysadmin 加入/延期。
13. 重复加入 409。
14. 延期缺原因、解除后延期 409。
15. 代创建复用时长/黑名单校验。
16. 投诉确认通知管理员。

全量：`python -m pytest -q` → **99 passed**（83 + 16）。

## 8. 未实现

- 预约修改、用户管理、授权界面、统计导出、外部通知。
- 压测、恢复演练、真实 SSO（演示口径）。

## 9. 文件清单

- `app.py`：补种路由、投诉关闭、黑名单、代创建、页面路由。
- `seed.py`：`_seed_missing_rule_params`。
- `schema.sql`：`reservations.admin_reason`。
- `templates/admin_complaints.html`、`complaints.html`、`admin_blacklists.html`、`admin_proxy_reservation.html`、`base.html`、`admin_home.html`、`reservations.html`、`records.html`。
- `tests/test_sprint9_backlog.py`、`tests/test_sprint8_baseline.py`（端口改 5009）。
- `VERSION.md`、`docs/changes-v0.9.md`、`docs/AC-mapping.md`、`docs/run.md`、`docs/environment.md`、`docs/api.md`。
- `system/README.md`、`system/versions.md`、`system/启动系统.bat`。
