# v0.10 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.10 |
| 日期 | 2026-11-12 |
| 基线 | v0.9（保留可运行，端口 5009） |
| SRS | V1.6（2026-11-12） |
| 主题 | S10 治理扩展（TASK-S10-01—04） |
| 端口 | 5010 |
| 数据库 | `data\app.db`（本版独立） |
| 测试结果 | **117 passed；AC 68/68（不变）** |

## 1. 范围来源

SRS V1.6 将用户信息管理、CSV 统计导出、接近阈值提醒、管理员授权维护作为本期扩展；旧结论保留，基线索引登记 CR-02。

## 2. TASK-S10-01 用户信息

- 新增 `PUT /api/me/contact`：登录用户修改本人联系方式；`student_no/name/role/account_status` 字段出现即 400；写审计“修改联系方式”（联系方式脱敏）。
- 新增 `GET /api/system/users`：仅系统管理员；按学号/姓名/角色筛选分页；联系方式脱敏。
- 新增 `/sysadmin/users` 页面；学生首页增加联系方式修改表单。
- 管理员/学生访问用户查询 403；管理员不获得他人完整联系方式。

## 3. TASK-S10-02 授权维护

- 新增 `GET/POST /api/system/admin-room-assignments`、`POST .../revoke`：系统管理员授予/撤销“管理员—自习室”授权；重复授予 409；写审计“授予管理员授权”“撤销管理员授权”。
- 新增 `/sysadmin/assignments` 页面。
- 资源、实时、座位历史、记录、分析、评价等已有按 `admin_room_ids` 过滤；投诉新增 `room_id` 并按授权室过滤（无法解析房间的历史投诉保持全管理员可见）。
- 授权变更即时生效；撤权后跨室/原授权室访问 403。

## 4. TASK-S10-03 阈值提醒

- `_create_auto_violation` 在有效违约计数达到 `threshold-1` 时发送一次“接近黑名单阈值”通知。
- 使用 `event_key=user:{id}:near_blacklist:{threshold}` 去重；重复扫描不重复发送；进入黑名单后不再补发。
- 阈值 1 时不发送（无 threshold-1 的有效计数）。

## 5. TASK-S10-04 统计导出

- 新增 `GET /api/analytics/export`：按 `date_from`、`date_to`、`room_id` 筛选，返回 UTF-8 BOM CSV。
- CSV 内容：各自习室预约量/违约量 + 统计指标；不含姓名、学号、联系方式。
- 权限：admin/sysadmin/logistics；学生 403；admin 仅授权自习室。
- 写审计“统计导出”。
- 分析页增加“导出 CSV”按钮。

## 6. 数据库

- `complaints` 新增 `room_id INTEGER REFERENCES rooms(id)`；创建投诉时从 `object_ref`（座位编号/自习室名）解析。
- 其余表结构不变。

## 7. 测试

新增 `tests/test_sprint10_governance.py` 18 条，覆盖：
- 联系方式修改/不可改字段/查询权限/脱敏；
- 授权授予、撤权、跨室 403、审计、重复授权 409；
- 投诉范围随授权变化；
- 阈值提醒一次、入黑不重复；
- CSV 三角色可用、学生 403、无个人信息、房间范围过滤、审计。

全量：`python -m pytest -q` → **117 passed**（99 + 18）。

## 8. 未实现

- 预约修改、外部通知、压测/恢复演练。
- 用户管理以外的扩展（统计维度扩展等）仍按 Q-39 后续。

## 9. 文件清单

- `app.py`：联系方式、用户查询、授权维护、投诉房间范围、阈值提醒、CSV 导出。
- `schema.sql`：`complaints.room_id`。
- `templates/`：`student_home.html`、`sysadmin_users.html`、`sysadmin_assignments.html`、`analytics.html`、`base.html`、`admin_complaints.html`。
- `tests/test_sprint10_governance.py`、`tests/test_sprint8_baseline.py`（端口 5010）。
- `VERSION.md`、`docs/changes-v0.10.md`、`docs/AC-mapping.md`、`docs/run.md`、`docs/environment.md`、`docs/api.md`。
- `system/README.md`、`system/versions.md`、`system/启动系统.bat`。
