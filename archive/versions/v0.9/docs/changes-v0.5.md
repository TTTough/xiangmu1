# v0.5 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.5 |
| 日期 | 2026-10-29 |
| 基线 | v0.4（保留可运行，端口 5004） |
| SRS | V1.3 |
| 主题 | Sprint 5：评价与投诉 |
| 端口 | 5005 |
| 测试结果 | **61 passed；AC 覆盖 55 / 68** |

## 1. 新增功能与 AC

### 评价（FR-08）

- 新增 `evaluations` 表：目标类型座位/自习室、评分、评论、隐藏字段、唯一约束 `(user_id,target_type,target_id)`。
- 新增 `POST /api/evaluations`：
  - 必须存在该学生对目标对象的「已完成」预约（AC-08-01）；
  - 同一对象重复评价返回 409 `ALREADY_EVALUATED`（AC-08-02）；
  - 评分校验 1—5。
- 新增 `GET /api/evaluations/summary`：仅统计未隐藏评价的平均分与条数（AC-08-04）。
- 新增 `POST /api/admin/evaluations/{id}/hide`：管理员填写理由隐藏评价，隐藏项不计入平均分；写审计（AC-08-03）。
- 新增页面 `/evaluations` 与 `/admin/evaluations`。

### 投诉（FR-09）

- 新增 `complaints` 表：投诉人、对象类型/引用、被投诉学生、类型、内容、证据、处理人、受理/反馈/关闭时间、复核标记。
- 新增 `POST /api/complaints`：
  - 仅登录学生可提交（AC-09-02）；
  - 「其他用户」必须提供被投诉学生学号；
  - 创建为「待受理」，通知管理员（AC-09-01）。
- 新增 `GET /api/complaints/{id}`：仅投诉本人或管理员；被投诉学生姓名/学号/联系方式脱敏（AC-09-06）。
- 新增管理员受理 `POST /api/admin/complaints/{id}/accept` 与反馈 `.../feedback`（AC-09-03）。
- 新增学生复核 `POST /api/complaints/{id}/review`：仅一次（AC-09-04）。
- 维护扫描新增 `auto_close_complaints()`：超过 P-13 时限的已回复投诉自动关闭并通知，返回 `complaints_auto_closed` 计数（AC-09-05）。
- 新增页面 `/complaints` 与 `/admin/complaints`。

## 2. 数据库变更（全新 v0.5 数据库，不做跨版本迁移）

| 变更 | 说明 |
|---|---|
| `evaluations` | 评价实体，含隐藏标记与唯一约束 |
| `complaints` | 投诉单实体，含复核一次性标记 |
| 索引 | 评价目标、投诉状态、投诉人 |

## 3. 测试

新增 10 条 AC 测试：

- `tests/test_sprint5_evaluations.py`：AC-08-01—04，共 4 条。
- `tests/test_sprint5_complaints.py`：AC-09-01—06，共 6 条。

继承 v0.1—v0.4 的 51 条测试全部通过。总计 **61 passed**，AC 覆盖 **55 / 68**。

## 4. 未完成 / 已知限制

- FR-11 数据分析、FR-12 通知中心、FR-13 完整参数配置页、AC-14 之外的审计扩展仍待后续 Sprint。
- 投诉对象为「管理员」时的回避/上级仲裁（Q-10）未实现，当前管理员可处理所有投诉。
- 投诉人主动确认关闭的入口未开放；当前闭环为受理→反馈→复核/超时自动关闭。
- 评价匿名（Q-14）未实现，当前为实名评价。
- 评价可见评论列表未单独页面展示，当前提供平均分/条数摘要与管理员管理页。
- 通知仍为系统内最小实现。
- v0.1—v0.4 目录未改动，分别继续使用 5001—5004 与各自数据库。
