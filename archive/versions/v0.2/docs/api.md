# v0.2 接口说明

基地址：`http://127.0.0.1:5002`。除 `/login` 外，JSON API 均依赖 Flask 会话 Cookie。
浏览器/客户端先 `POST /login`，后续请求携带 Cookie。权限在服务端校验。

## 1. 页面路由

| 方法 | 路径 | 允许角色 | 说明 | 对应需求 / AC |
|---|---|---|---|---|
| GET | `/` | 已登录 | 按角色跳转工作台 | FR-01 |
| GET/POST | `/login` | 公开 | 登录页 / 模拟 SSO | FR-01、AC-01-01、AC-01-02、AC-01-04 |
| POST | `/logout` | 已登录 | 退出并清空会话 | FR-01 |
| GET | `/student` | 学生 | 学生工作台；不呈现管理入口 | AC-01-01 |
| GET | `/seats` | 已登录 | 座位查询与预约页面 | FR-06、AC-06-01 |
| GET | `/reservations` | 学生 | 本人预约列表与取消入口 | FR-04、AC-04-01、AC-04-02 |
| GET | `/usage` | 学生 | 签到 / 签退 | FR-04、AC-04-03—06 |
| GET | `/violations` | 学生 | 本人违约记录与申诉入口 | FR-05、AC-05-03、AC-05-04 |
| GET | `/credit` | 学生 | 信用状态、剩余解除时间与解除条件 | FR-10、AC-10-05 |
| GET | `/admin` | 自习室管理员 | 管理工作台和管理入口 | AC-01-02 |
| GET | `/admin/appeals` | 自习室管理员 | 申诉复核页 | AC-05-03、AC-05-07 |
| GET | `/admin/blacklists` | 自习室管理员 | 黑名单管理页 | AC-10-04 |
| GET | `/admin/maintenance` | 自习室管理员 | 手动触发维护扫描 | AC-05-01、AC-05-02、AC-10-03 |

## 2. JSON API

| 方法 | 路径 | 允许角色 | 说明 | 对应 AC |
|---|---|---|---|---|
| POST | `/login` | 公开 | JSON 登录；使用 JSON 请求体时返回 JSON | AC-01-01、AC-01-02、AC-01-04 |
| GET | `/api/me` | 已登录 | 当前用户、角色和账号状态 | FR-01 |
| GET | `/api/seats` | 已登录 | 多条件查询座位并标注可用性 | AC-06-01 |
| POST | `/api/reservations` | 学生 | 创建预约，事务内校验并写入 | AC-03-01—AC-03-05 |
| GET | `/api/reservations/my` | 学生 | 查询本人预约 | FR-06、NFR-07 |
| POST | `/api/reservations/{id}/cancel` | 学生 | 开始前取消预约 | AC-04-01、AC-04-02 |
| POST | `/api/reservations/{id}/checkin` | 学生 | 窗口内签到 | AC-04-03、AC-04-04、AC-04-06 |
| POST | `/api/reservations/{id}/checkout` | 学生 | 签退并记录实际时长 | AC-04-05 |
| POST | `/api/violations/{id}/appeal` | 学生 | 在申诉期内发起申诉 | AC-05-03、AC-05-04 |
| GET | `/api/credit` | 学生 | 本人信用状态 | AC-10-05 |
| POST | `/api/admin/violations/{id}/appeal` | 自习室管理员 | 判定申诉成立 / 不成立 | AC-05-03、AC-05-07 |
| POST | `/api/admin/blacklists/{id}/release` | 自习室管理员 | 提前解除黑名单（原因必填） | AC-10-04 |
| POST | `/api/admin/scan` | 自习室管理员 | 手动触发维护扫描 | AC-05-01、AC-05-02、AC-10-03 |
| POST | `/api/admin/manual-violation` | 自习室管理员 | 管理端点占位；用于验证服务端角色边界 | AC-01-03（完整 AC-07-03 未实现） |

### 2.1 登录

请求：

```http
POST /login
Content-Type: application/json

{"student_no":"246003384","password":"student123"}
```

成功（200）：

```json
{
  "message": "登录成功",
  "user": {
    "id": 1,
    "student_no": "246003384",
    "name": "杨子涵",
    "role": "student",
    "role_label": "学生（R-01）",
    "account_status": "正常"
  },
  "redirect": "/student"
}
```

锁定（423）：

```json
{
  "error": {
    "code": "ACCOUNT_LOCKED",
    "message": "账号处于锁定期间，拒绝登录；剩余解锁时间约 15 分钟"
  },
  "remaining_minutes": 15,
  "locked_until": "2026-10-16 08:45:00"
}
```

其他错误码：`INVALID_CREDENTIALS`（401）、`MISSING_FIELD`（400）。
连续失败阈值、锁定时长从 `rule_params` 的 P-20、P-21 读取。

### 2.2 座位查询

```http
GET /api/seats?building=图书馆&zone_type=静音区&date=2026-10-17&start=09:00&end=11:00&seat_type=带电源
Cookie: session=...
```

查询参数：

| 参数 | 必填 | 说明 |
|---|---|---|
| `building` | 否 | 楼栋，精确匹配 |
| `room_id` | 否 | 自习室 ID |
| `zone_id` | 否 | 区域 ID |
| `zone_type` | 否 | 区域类型，如“静音区”“讨论区”“电源区” |
| `seat_type` | 否 | 普通 / 带电源 / 靠窗 / 隔断 |
| `date` | 否 | `YYYY-MM-DD`；提供后计算当日空档 |
| `start`、`end` | 否 | `HH:MM`，必须同时提供且依赖 `date` |
| `only_available` | 否 | `1` 时只返回符合条件且可约的座位 |

响应示例（节选）：

```json
{
  "count": 1,
  "seats": [
    {
      "id": 1,
      "code": "A-01",
      "seat_type": "带电源",
      "current_status": "空闲",
      "is_bookable": true,
      "room": {"name": "图书馆三层自习室", "building": "图书馆", "open_from": "08:00", "open_to": "22:00", "status": "开放"},
      "zone": {"name": "静音区", "type": "静音区"},
      "available_for_slot": true,
      "available_slots": [{"start": "08:00", "end": "22:00"}]
    }
  ],
  "note": "current_status 是座位当前展示状态；available_for_slot 是所查日期/时段是否可预约；available_slots 是所查日期内的连续空档。"
}
```

`current_status` 取当前座位展示状态；跨日期、非所查时段是否可约请以 `available_for_slot` 为准（相关展示口径见 `open-questions.md`）。

### 2.3 创建预约

```http
POST /api/reservations
Content-Type: application/json
Cookie: session=...

{
  "seat_id": 1,
  "reservation_date": "2026-10-17",
  "start_time": "09:00",
  "end_time": "11:00"
}
```

成功（201）：

```json
{
  "message": "预约成功",
  "reservation": {
    "id": 1,
    "reservation_no": "RS20261017-4F2A1B",
    "seat_id": 1,
    "seat_code": "A-01",
    "reservation_date": "2026-10-17",
    "start_time": "09:00",
    "end_time": "11:00",
    "status": "待生效",
    "source": "学生自助",
    "seat_status": "已预约",
    "notification": {"type": "预约成功", "delivery_result": "系统内消息已送达"}
  }
}
```

规则拒绝（409）：

| 错误码 | 含义 | 对应规则 |
|---|---|---|
| `BLACKLISTED` | 黑名单期间禁止新预约 | BR-13、AC-03-02 |
| `ACTIVE_RESERVATION_LIMIT` | 达到同时有效预约上限 | BR-04、AC-03-03 |
| `DURATION_OUT_OF_RANGE` | 时长不在 [30, 240] 分钟 | BR-05、AC-03-04 |
| `ADVANCE_LIMIT` | 超过提前 7 天 | BR-06、AC-03-04 |
| `OUTSIDE_OPEN_HOURS` | 时段超出开放时间 | BR-03 |
| `SEAT_DISABLED` | 座位停用 | BR-23、ST-10 |
| `SEAT_TIME_CONFLICT` | 同时段已被占用（含并发） | AC-03-05、NFR-05 |

其他：`START_IN_PAST`（409）、`INVALID_TIME_RANGE`（400）、`SEAT_NOT_FOUND`（404）、`FORBIDDEN`（403，非学生角色）。失败请求不创建预约单、不改变座位状态，但会写入一条拒绝审计。

### 2.4 取消预约

```http
POST /api/reservations/1/cancel
Cookie: session=...
```

成功（200）：

```json
{
  "message": "取消成功",
  "reservation": {
    "id": 1,
    "reservation_no": "RS20261017-4F2A1B",
    "status": "已取消",
    "seat_code": "A-01",
    "seat_status": "空闲",
    "cancelled_at": "2026-10-16 08:31:00",
    "violation_created": false
  }
}
```

开始后取消（409）：`CANCEL_WINDOW_CLOSED`，预约与座位状态保持（AC-04-02）。
非本人预约：403 `FORBIDDEN`；不存在：404；状态不可取消：409 `NOT_CANCELLABLE`。

### 2.5 签到

```http
POST /api/reservations/1/checkin
Content-Type: application/json

{"seat_code":"A-01","method":"二维码"}
```

成功（200）：

```json
{
  "message": "签到成功",
  "checkin": {
    "reservation_id": 1,
    "reservation_no": "RS20261017-4F2A1B",
    "reservation_status": "使用中",
    "seat_code": "A-01",
    "seat_status": "使用中",
    "checkin_at": "2026-10-16 08:30:00",
    "method": "二维码",
    "window": {"start": "08:15", "end": "08:45"}
  }
}
```

错误码：`CHECKIN_WINDOW_NOT_STARTED`（409，早于签到窗口）、`CHECKIN_WINDOW_CLOSED`（409，超过签到截止）、`SEAT_MISMATCH`（409，座位号不一致）、`NOT_CHECKINABLE`（409，状态不是待签到）、`INVALID_CHECKIN_METHOD`（400）。失败时状态与签到记录不变。对应 AC-04-03、AC-04-04、AC-04-06。

### 2.6 签退

```http
POST /api/reservations/1/checkout
Cookie: session=...
```

成功（200）返回预约单变为「已完成」、座位释放、`checkout_at` 与 `actual_minutes`。对应 AC-04-05。
错误：`NOT_USING`、`CHECKIN_MISSING`、`CHECKOUT_AFTER_END`（409）。

### 2.7 维护扫描

```http
POST /api/admin/scan
Cookie: session=...
```

仅管理员。返回：

```json
{
  "message": "扫描完成",
  "scan": {
    "promoted_to_checkin": 0,
    "v1_created": 1,
    "v2_created": 0,
    "blacklists_expired": 0
  },
  "at": "2026-10-16 08:30:00"
}
```

扫描在单一事务内执行：黑名单到期恢复、待生效→待签到、V1/V2 自动违约、达到阈值时的黑名单生效。同一预约单同一违约类型由数据库唯一索引兜底，不重复生成。对应 AC-05-01、AC-05-02、AC-05-06、AC-10-01、AC-10-03。后台定时线程调用同一服务。

### 2.8 学生申诉

```http
POST /api/violations/1/appeal
Content-Type: application/json

{"reason":"签到设备故障，已按时到场"}
```

成功（200）：记录状态变为「申诉中」；仅本人、状态「生效中」且距生成时间不超过 P-09 的 3 个自然日可提交。
错误：`NOT_APPEALABLE`（409）、`APPEAL_WINDOW_CLOSED`（409）、`FORBIDDEN`（403）。对应 AC-05-03、AC-05-04。

### 2.9 管理员申诉复核

```http
POST /api/admin/violations/1/appeal
Content-Type: application/json

{"decision":"成立","conclusion":"核实签到设备故障，申诉成立"}
```

`decision` 接受「成立」「不成立」（也兼容 `approve` / `reject`），`conclusion` 必填。

- 成立：记录→「申诉成立已撤销」，有效违约计数回退；若低于阈值，生效中黑名单可自动解除。
- 不成立：记录→「申诉不成立已终结」，计数保持。

对应 AC-05-03、AC-05-07；管理员、结论与前后状态写入审计日志。

### 2.10 信用状态

```http
GET /api/credit
Cookie: session=...
```

返回：

```json
{
  "credit": {
    "account_status": "黑名单",
    "is_blacklisted": true,
    "effective_violation_count": 3,
    "blacklist_threshold": 3,
    "blacklist_until": "2026-10-20 08:30:00",
    "remaining_minutes": 5760,
    "release_conditions": ["黑名单期限届满后由系统自动解除", "..."],
    "active_blacklist_record": {"id": 1, "reason": "有效违约累计达到 3 次"}
  }
}
```

对应 AC-10-05。黑名单期间预约接口返回 409 `BLACKLISTED`（AC-10-02）。

### 2.11 管理员提前解除黑名单

```http
POST /api/admin/blacklists/1/release
Content-Type: application/json

{"reason":"学生提交设备故障证明，经核实提前解除"}
```

原因必填；成功（200）后记录变为「已解除」，账号恢复「正常」，通知学生并写审计日志（AC-10-04）。
未填原因：400 `MISSING_FIELD`；记录非生效中：409 `BLACKLIST_NOT_ACTIVE`。

### 2.12 管理权限占位接口

学生调用 `POST /api/admin/manual-violation`：403 `FORBIDDEN`，无数据变更（AC-01-03）。

管理员调用：501 `NOT_IMPLEMENTED`。手动违约登记（FR-07、AC-07-03）安排在后续 Sprint。

## 3. 通用错误格式

```json
{"error": {"code": "ERROR_CODE", "message": "可理解的中文说明"}}
```

| HTTP 状态 | 典型含义 |
|---|---|
| 400 | 参数缺失或格式错误 |
| 401 | 未登录、会话失效、凭证错误 |
| 403 | 服务端角色/归属校验拒绝 |
| 404 | 资源不存在 |
| 409 | 业务规则冲突，状态不变 |
| 423 | 账号锁定 |
| 501 | 本 Sprint 未实现的管理端点 |

审计字段：`actor_name`、`actor_role`、`action`、`target_type`、`target_id`、`before_json`、`after_json`、`result`、`created_at`，对应 DM-13 / AC-14-01、AC-14-02 的字段基础。
