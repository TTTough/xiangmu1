# v0.2 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.2 |
| 日期 | 2026-10-29 |
| 基线 | v0.1（已完整保留，可继续在 5001 运行） |
| SRS | V1.3 |
| 主题 | Sprint 2：签到/签退、自动违约、申诉复核、黑名单与信用状态 |
| 端口 | 5002 |
| 测试结果 | **32 passed** |

## 1. 新增功能与 AC

### 签到 / 签退（FR-04）

- 新增 `POST /api/reservations/{id}/checkin`：校验本人、状态、签到窗口、座位号、签到方式；成功写 `checkins`，预约与座位同步为「使用中」。
- 新增 `POST /api/reservations/{id}/checkout`：写签退时间与 `actual_minutes`，预约转「已完成」，座位按是否存在其他有效预约重新计算状态。
- 新增 `/usage` 页面：展示待签到/使用中预约，支持二维码/座位编号签到与签退。
- 覆盖 AC-04-03—AC-04-06。

### 自动违约与申诉（FR-05）

- 新增维护扫描 `run_maintenance_scan()`：推进待生效→待签到；生成 V1 未签到、V2 未签退；更新预约/座位/计数/通知/审计。
- 新增 `POST /api/admin/scan` 与 `/admin/maintenance` 手动触发页。
- `python app.py` 启动守护线程，扫描周期读取 `rule_params.violation_scan_seconds`（P-15，seed 默认 60 秒）。
- 新增 `POST /api/violations/{id}/appeal`：本人、生效中、3 个自然日内可申诉。
- 新增 `POST /api/admin/violations/{id}/appeal`：管理员判定成立/不成立；成立回退计数，不成立保持有效。
- 新增 `/violations` 学生页、`/admin/appeals` 管理员复核页。
- 同预约单同违约类型加数据库唯一索引，扫描重复执行不重复记录。
- 覆盖 AC-05-01—AC-05-07。

### 黑名单与信用（FR-10）

- 新增自动黑名单：有效违约计数达到 `blacklist_threshold`（P-07）时生成 `blacklists` 记录、更新账号状态、通知学生、写审计。
- 新增到期恢复：扫描把到期的生效记录标为「已到期」，无其他生效记录时账号恢复「正常」并通知；不自动清零违约计数（Q-06 未确认）。
- 新增管理员提前解除：`POST /api/admin/blacklists/{id}/release`，原因必填，记录解除原因与审计。
- 新增 `/credit` 与 `GET /api/credit`：显示账号状态、有效违约次数、剩余解除时间、解除条件。
- 新增 `/admin/blacklists` 管理员页。
- 覆盖 AC-10-01—AC-10-05。

## 2. 数据库变更（全新 v0.2 数据库，不做跨版本迁移）

| 变更 | 说明 |
|---|---|
| `users.effective_violation_count` | 新增有效违约计数，CHECK >= 0 |
| `violations.appeal_at` | 申诉发起时间 |
| `violations.appeal_judged_at` | 申诉复核时间 |
| `violations.appeal_judged_by` | 复核管理员 |
| `uq_violations_reservation_type` | 同一预约单同一违约类型唯一（BR-11） |
| `notifications` | 继续用于预约、违约、黑名单、申诉结果通知；完整 FR-12 仍未实现 |

## 3. 页面与接口

新增页面：`/usage`、`/violations`、`/credit`、`/admin/appeals`、`/admin/blacklists`、`/admin/maintenance`。

新增 API：checkin、checkout、student appeal、admin appeal decision、blacklist release、credit、admin scan。详细字段见 `docs/api.md`。

## 4. 测试

新增测试文件：

- `tests/test_sprint2_usage.py`：AC-04-03—06，共 4 条。
- `tests/test_sprint2_violations.py`：AC-05-01—07 共 8 条（覆盖再次申诉分支），另加 1 条后台扫描线程测试。
- `tests/test_sprint2_blacklist.py`：AC-10-01—05，共 5 条。

继承 v0.1 的 14 条测试全部保留并通过。总计 **32 passed**。

## 5. 未完成 / 已知限制

- FR-02 资源维护、FR-07 实时座位管理与手动违约登记（V3）、FR-08 评价、FR-09 投诉、FR-11 数据分析、FR-13 参数配置、FR-14 完整审计仍未实现。
- 通知仅系统内最小实现，不包含外部短信/公众号通道。
- 定时扫描为单进程守护线程；多进程部署需外部调度与互斥。
- 签到窗口状态推进、V1/V2 双记录冲突、黑名单计数清零等在 `docs/open-questions.md` 中标注为临时口径。
- v0.1 目录未改动，继续使用 5001 与自身数据库。
