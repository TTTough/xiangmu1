# v0.11 改动清单

| 项目 | 内容 |
|---|---|
| 版本 | v0.11 |
| 日期 | 2026-11-12 |
| 基线 | v0.10（保留可运行，端口 5010） |
| SRS | V1.7（2026-11-12） |
| 主题 | S11 预约修改（跨自习室、最多一次） |
| 端口 | 5011 |
| 数据库 | `data\app.db`（本版独立） |
| 测试结果 | **128 passed；AC 70/70** |

## 1. 范围来源

SRS V1.7 将 FR-04 预约修改恢复为本期必做，允许跨自习室；新增 AC-04-07/08，AC 总数 68→70。旧结论保留，基线索引登记 CR-03。

## 2. 数据库

- `reservations` 新增 `modify_count INTEGER NOT NULL DEFAULT 0`、`modified_at TEXT`。
- 其余表结构不变。

## 3. API

- 新增 `PUT /api/reservations/{id}`：
  - 权限：仅预约本人；其他学生 403。
  - 状态：仅“待生效”且开始时刻前；已开始 409 `MODIFY_WINDOW_CLOSED`，其他状态 409 `NOT_MODIFIABLE_STATUS`。
  - 次数：`modify_count >= 1` 返回 409 `MODIFY_LIMIT`。
  - 请求：`date`、`from`、`to`、`room_id`、`zone_id`、`seat_id`。
  - 校验：账号黑名单、有效预约上限（排除自身）、时长、提前天数、开始时刻、目标自习室开放、座位属于目标室/区域、座位未停用、目标时段无冲突（排除自身）。
  - 事务：更新预约、`modify_count+1`、`modified_at`、旧/新座位状态重算、审计、通知同一事务。
  - 成功：预约单号不变；旧座位释放、新座位占用；两室状态正确。
- 新增页面 `GET /reservations/{id}/modify`；学生端“我的预约”仅对待生效且未修改的预约显示“修改”。

## 4. 校验失败行为

以下情况拒绝，原预约与原座位不变：

- 目标时段冲突（409 `SEAT_TIME_CONFLICT`）
- 目标自习室关闭（409 `ROOM_CLOSED`）
- 目标座位停用（409 `SEAT_DISABLED`）
- 已修改过（409 `MODIFY_LIMIT`）
- 已开始（409 `MODIFY_WINDOW_CLOSED`）
- 非法时长（409 `DURATION_OUT_OF_RANGE`）、超提前天数（409 `ADVANCE_LIMIT`）
- 他人预约（403）、状态不允许（409）

## 5. 测试

新增 `tests/test_sprint11_modify.py` 11 条：
1. 跨室修改成功（AC-04-07）
2. 同室修改成功（AC-04-07）
3. 目标冲突，原预约不变（AC-04-08）
4. 目标自习室关闭
5. 目标座位停用
6. 超过修改次数
7. 已开始
8. 非法时长/提前天数
9. 他人修改 403、状态不允许
10. 修改页面
11. 并发修改与新建抢同一目标座位，仅 1 条成功

全量：`python -m pytest -q` → **128 passed**（117 + 11）。

## 6. 未实现

- 管理员代改、开始后修改、多次修改。
- 外部通知、压测/恢复演练。

## 7. 文件清单

- `app.py`：`modify_reservation`、`PUT /api/reservations/{id}`、修改页面。
- `schema.sql`：`modify_count`、`modified_at`。
- `templates/reservations.html`、`reservation_modify.html`。
- `tests/test_sprint11_modify.py`、`tests/test_sprint8_baseline.py`（端口 5011）。
- `VERSION.md`、`docs/changes-v0.11.md`、`docs/AC-mapping.md`、`docs/run.md`、`docs/environment.md`、`docs/api.md`。
- `system/README.md`、`system/versions.md`、`system/启动系统.bat`。
