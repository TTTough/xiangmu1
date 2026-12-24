# v0.4 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.4 |
| 日期 | 2026-10-29 |
| 基线 | v0.3（保留可运行，端口 5003） |
| SRS | V1.3 |
| 主题 | Sprint 4：记录查询收口 + 审计日志 |
| 端口 | 5004 |
| 测试结果 | **51 passed；AC 覆盖 45 / 68** |

## 1. 新增功能与 AC

### 预约记录查询（FR-06）

- 新增 `GET /api/reservations`：分页查询预约记录，支持日期区间、状态、自习室、页码与每页条数。
- 数据范围：
  - 学生仅本人（AC-06-02）；
  - 自习室管理员仅被授权自习室（AC-06-03）；
  - 系统管理员/后勤全量只读。
- 新增 `/records` 页面；上一页/下一页链接保留当前全部筛选条件（AC-06-04）。
- 列表中的学生姓名与学号脱敏。
- 分页默认每页 10 条，最大 100 条。

### 审计日志（FR-14）

- 新增系统管理员测试账号：`900000002 / sysadmin123`（R-03）。
- 新增 `/sysadmin` 系统管理工作台与 `/sysadmin/audit` 审计日志页。
- 新增 `GET /api/system/audit-logs`：支持操作人、操作类型、目标对象、日期区间筛选与分页（AC-14-01、AC-14-04）。
- 审计详情同时返回并展示 `before` / `after` JSON（AC-14-02）。
- 新增 `PUT /api/system/rule-params/{key}` 最小参数更新接口，用于产生真实“参数变更”审计；完整参数配置页留待后续 Sprint。
- 新增显式拒绝 `PUT/PATCH/DELETE /api/system/audit-logs/{id}`，返回 403 `AUDIT_LOG_IMMUTABLE`；数据库原有不可改删触发器继续兜底（AC-14-03）。
- 登录、预约、取消、签到、签退、自动违约、申诉、复核、停用座位、V3、黑名单与资源操作均已接入审计；新增全操作覆盖测试。

## 2. 数据库变更

无新表、无字段迁移。v0.4 使用全新独立数据库；`audit_logs` 的 `trg_audit_logs_no_update`、`trg_audit_logs_no_delete` 触发器继续生效。

## 3. 新增页面与接口

- 页面：`/records`、`/sysadmin`、`/sysadmin/audit`。
- API：`GET /api/reservations`、`GET /api/system/audit-logs`、`PUT /api/system/rule-params/{key}`、`PUT/PATCH/DELETE /api/system/audit-logs/{id}`。
- 详见 `docs/api.md`。

## 4. 测试

新增 9 条测试：

- `tests/test_sprint4_records.py`：AC-06-02、AC-06-03、AC-06-04，共 3 条。
- `tests/test_sprint4_audit.py`：
  - AC-14-01、AC-14-02、AC-14-03、AC-14-04，各 1 条；
  - 审计接口仅系统管理员可用，1 条；
  - 登录/预约/取消/签到/签退/自动违约/申诉/复核/停用/V3 全操作审计集成，1 条。

继承 v0.1—v0.3 的 42 条测试全部通过。总计 **51 passed**，覆盖 **45 / 68** 条 AC。

## 5. 未完成 / 已知限制

- AC-13（参数配置）完整范围仍未实现；当前仅提供最小参数更新接口供审计验证。
- 评价、投诉、数据分析、通知中心等 AC 仍待后续 Sprint。
- `page_size` 上限 100、默认值属实现约定，SRS 未规定，已记录到 open-questions。
- 审计查询仅系统管理员可访问，符合权限矩阵第 25 行。
- 审计日志保留期限仍依赖 P-19 待确认。
- v0.1/v0.2/v0.3 目录未改动，分别继续使用 5001/5002/5003 与各自数据库。
