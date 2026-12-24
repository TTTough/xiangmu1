# v0.3 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.3 |
| 日期 | 2026-10-29 |
| 基线 | v0.2（保留可运行，端口 5002） |
| SRS | V1.3 |
| 主题 | Sprint 3：资源维护、实时座位、V3 手动违约与座位历史 |
| 端口 | 5003 |
| 测试结果 | **42 passed** |

## 1. 新增功能与 AC

### 自习室与座位资源维护（FR-02）

- 新增管理员—自习室授权表 `admin_room_assignments`，seed 将管理员授权到图书馆三层自习室。
- 新增 `/admin/resources` 资源维护页。
- 新增 `POST /api/admin/rooms`：新增自习室并授权当前管理员。
- 新增 `POST /api/admin/rooms/{id}/zones`：新增区域，校验自习室授权。
- 新增 `POST /api/admin/zones/{id}/seats`：新增座位，初始状态固定「空闲」。
- 新增 `POST /api/admin/seats/{id}/disable`：停用座位，取消未来待生效/待签到预约，不记违约，通知学生并留痕。
- 新增 `POST /api/admin/seats/{id}/restore`：恢复座位，原因必填。
- 新增显式拒绝端点 `POST /api/admin/seats/{id}/status`：任何角色直接改写座位状态均返回 403。
- 覆盖 AC-02-01、AC-02-02、AC-02-03、AC-02-04。

### 实时座位与手动违约（FR-07）

- 新增 `/admin/realtime` 页面和 `GET /api/admin/realtime`：按区域展示座位矩阵；颜色区分四种状态；使用中座位显示脱敏姓名/学号与预约时段。
- 新增 `POST /api/admin/seats/{id}/manual-violation`：填写原因登记 V3，生成违约记录、预约置「已违约」、释放座位、通知学生、写审计；无有效预约时要求提供被登记学生学号。
- 新增 `POST /api/admin/reservations/{id}/release`：管理员提前释放/取消预约，原因必填，取消并通知。
- 新增 `/admin/seats/{id}/history` 页面和 `GET /api/admin/seats/{id}/history`：展示历史预约、脱敏使用者、签到签退、实际使用时长与违约情况。
- 新增 `GET /api/admin/resources` 供页面/接口查看授权范围三级结构。
- 覆盖 AC-07-01、AC-07-02、AC-07-03、AC-07-04、AC-07-05、AC-07-06。

## 2. 数据库变更（全新 v0.3 数据库，不做跨版本迁移）

| 变更 | 说明 |
|---|---|
| `admin_room_assignments` | 管理员—自习室授权关系，`UNIQUE(admin_user_id, room_id)` |
| 索引 `idx_admin_room_user` | 按管理员查询授权范围 |

v0.2 已存在的 `users`、`rooms`、`zones`、`seats`、`reservations`、`checkins`、`violations`、`blacklists`、`notifications`、`audit_logs`、`rule_params` 结构继续沿用。

## 3. 页面与接口

新增页面：`/admin/resources`、`/admin/realtime`、`/admin/seats/{id}/history`。

新增接口：`/api/admin/resources`、`/api/admin/rooms`、`/api/admin/rooms/{id}/zones`、`/api/admin/zones/{id}/seats`、`/api/admin/seats/{id}/disable|restore|status|manual-violation|history`、`/api/admin/realtime`、`/api/admin/reservations/{id}/release`。详见 `docs/api.md`。

## 4. 测试

新增测试：

- `tests/test_sprint3_resources.py`：AC-02-01—04，共 4 条。
- `tests/test_sprint3_realtime.py`：AC-07-01—06，共 6 条。
- `tests/sprint3_helpers.py`：构造未授权自习室与座位。

继承 v0.1/v0.2 的 32 条测试全部通过。总计 **42 passed**。

## 5. 未完成 / 已知限制

- FR-08 评价、FR-09 投诉、FR-11 数据分析、FR-13 参数配置、FR-14 的完整操作审计范围未实现。
- 资源维护当前支持新增与停用/恢复，既有自习室/区域/座位属性编辑未开放（见 OQ-22）。
- 管理员授权表由 seed/新增自习室自动授权，尚无授权管理界面（见 OQ-19）。
- 实时座位不自动轮询刷新；页面提供手动刷新。FR-11 的 10 秒自动刷新仍未实现。
- V3 在无有效预约时要求管理员提供被登记学生学号（见 OQ-20）。
- 使用中座位执行停用的当前使用者处置待确认（见 OQ-21）。
- 通知仍为系统内最小实现，不包含外部通道。
- v0.1、v0.2 目录未改动，分别继续使用 5001、5002 与各自数据库。
