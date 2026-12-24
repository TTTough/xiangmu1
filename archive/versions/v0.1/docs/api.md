# v0.1 接口说明

基地址：`http://127.0.0.1:5001`。除 `/login` 外，JSON API 均依赖 Flask 会话 Cookie。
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
| GET | `/admin` | 自习室管理员 | 管理工作台和预留管理入口 | AC-01-02 |

## 2. JSON API

| 方法 | 路径 | 允许角色 | 说明 | 对应 AC |
|---|---|---|---|---|
| POST | `/login` | 公开 | JSON 登录；使用 JSON 请求体时返回 JSON | AC-01-01、AC-01-02、AC-01-04 |
| GET | `/api/me` | 已登录 | 当前用户、角色和账号状态 | FR-01 |
| GET | `/api/seats` | 已登录 | 多条件查询座位并标注可用性 | AC-06-01 |
| POST | `/api/reservations` | 学生 | 创建预约，事务内校验并写入 | AC-03-01—AC-03-05 |
| GET | `/api/reservations/my` | 学生 | 查询本人预约 | FR-06、NFR-07 |
| POST | `/api/reservations/{id}/cancel` | 学生 | 开始前取消预约 | AC-04-01、AC-04-02 |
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

### 2.5 管理权限占位接口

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
