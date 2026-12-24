"""智慧自习室预约与管理系统 v0.1 — Sprint 1 应用入口。

实现范围：FR-01 登录与会话、FR-03 预约主链路、FR-04 取消预约、
FR-06 座位查询；审计字段按 FR-14 的基础要求落库。
所有权限和业务规则均在服务端校验（BR-21、NFR-07）。
"""
from __future__ import annotations

import math
import sqlite3
import uuid
from datetime import date as date_cls
from datetime import datetime, time as time_cls, timedelta
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

import db
from config import Config, ROLE_LABELS
from seed import seed_database

ACTIVE_STATUSES = ("待生效", "待签到", "使用中")
HOME_ENDPOINT = {"student": "student_home", "admin": "admin_home"}


class ApiError(Exception):
    """可安全展示给调用方的业务/权限错误（NFR-17）。"""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def wants_json() -> bool:
    return (
        request.path.startswith("/api/")
        or request.is_json
        or request.accept_mimetypes.best == "application/json"
    )


def get_now() -> datetime:
    """统一服务端时钟；测试通过 NOW_PROVIDER 注入假时间（NFR-18）。"""
    from flask import current_app

    provider = current_app.config.get("NOW_PROVIDER")
    value = provider() if provider else datetime.now()
    return value.replace(microsecond=0)


def fmt_dt(value: datetime) -> str:
    return value.replace(microsecond=0).strftime("%Y-%m-%d %H:%M:%S")


def parse_dt(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")


def parse_date(value: str) -> date_cls:
    return datetime.strptime(value, "%Y-%m-%d").date()


def parse_hm(value: str) -> time_cls:
    normalized = str(value).strip()
    if len(normalized) == 5 and normalized[2] == ":":
        try:
            return datetime.strptime(normalized, "%H:%M").time()
        except ValueError:
            pass
    raise ValueError("时间格式应为 HH:MM")


def hm_text(value: time_cls) -> str:
    return value.strftime("%H:%M")


def combine(date_text: str, time_text: time_cls) -> datetime:
    return datetime.combine(parse_date(date_text), time_text)


def minutes_between(start: time_cls, end: time_cls) -> int:
    return int((datetime.combine(date_cls.min, end) - datetime.combine(date_cls.min, start)).total_seconds() // 60)


def minutes_until(now: datetime, future: datetime) -> int:
    return max(0, math.ceil((future - now).total_seconds() / 60))


def public_user(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "student_no": row["student_no"],
        "name": row["name"],
        "department": row["department"],
        "role": row["role"],
        "role_label": ROLE_LABELS.get(row["role"], row["role"]),
        "account_status": row["account_status"],
        "failed_login_count": row["failed_login_count"],
        "locked_until": row["locked_until"],
        "blacklist_until": row["blacklist_until"],
    }


def role_label(role: str) -> str:
    return ROLE_LABELS.get(role, role)


def _unauthorized(message: str = "请先登录后再访问"):
    if wants_json():
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": message}}), 401
    flash(message, "error")
    return redirect(url_for("login", next=request.path))


def _forbidden(message: str):
    if wants_json():
        return jsonify({"error": {"code": "FORBIDDEN", "message": message}}), 403
    return (
        render_template(
            "error.html",
            status_code=403,
            title="越权访问",
            message=message,
        ),
        403,
    )


def _session_authenticated():
    """校验会话存在与空闲超时；成功时刷新活动时间。"""
    if g.get("user") is None:
        return _unauthorized()
    last_active = session.get("last_active_at")
    now = get_now()
    idle_minutes = db.get_rule_int(db.get_db(), "session_idle_minutes")
    if last_active:
        try:
            last_dt = datetime.fromisoformat(last_active)
        except ValueError:
            last_dt = None
        if last_dt is not None and (now - last_dt).total_seconds() > idle_minutes * 60:
            session.clear()
            g.user = None
            return _unauthorized(f"会话已因连续 {idle_minutes} 分钟无操作失效，请重新登录")
    session["last_active_at"] = fmt_dt(now)
    return None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        failure = _session_authenticated()
        if failure is not None:
            return failure
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            failure = _session_authenticated()
            if failure is not None:
                return failure
            if g.user["role"] not in roles:
                expected = "、".join(role_label(role) for role in roles)
                return _forbidden(f"越权：该操作仅限 {expected}；本次请求未产生任何数据变更（BR-21）")
            return view(*args, **kwargs)

        return wrapped

    return decorator


def home_for_role(role: str) -> str:
    return url_for(HOME_ENDPOINT.get(role, "student_home"))


# ---------------------------------------------------------------------------
# 认证：FR-01 / BR-25 / ST-32—ST-34
# ---------------------------------------------------------------------------


def authenticate_user(student_no: str, password: str, ip_address: str | None) -> dict:
    """执行模拟 SSO 认证、锁定判定和登录审计。

    对应 AC-01-01、AC-01-04；BR-25、ST-32、ST-33、ST-34。
    锁定按账号判定，不影响已有预约与签到签退。
    """
    conn = db.get_db()
    now = get_now()
    now_s = fmt_dt(now)

    with db.immediate_transaction(conn):
        row = conn.execute(
            "SELECT * FROM users WHERE student_no = ?", (student_no,)
        ).fetchone()
        if row is None:
            db.write_audit(
                conn,
                actor_user_id=None,
                actor_name=student_no,
                actor_role="—",
                action="登录",
                target_type="账号",
                target_id=student_no,
                before=None,
                after=None,
                result="失败：账号不存在",
                created_at=now_s,
                ip_address=ip_address,
            )
            return {
                "ok": False,
                "status": 401,
                "code": "INVALID_CREDENTIALS",
                "message": "学号或密码错误",
            }

        uid = int(row["id"])
        audit_role = role_label(row["role"])

        # ST-34：锁定期内拒绝登录，提示剩余时间；不建立会话。
        if row["account_status"] == "锁定":
            locked_until = parse_dt(row["locked_until"]) if row["locked_until"] else None
            if locked_until is not None and now < locked_until:
                remaining = minutes_until(now, locked_until)
                db.write_audit(
                    conn,
                    actor_user_id=uid,
                    actor_name=row["name"],
                    actor_role=audit_role,
                    action="登录",
                    target_type="账号",
                    target_id=row["student_no"],
                    before={"account_status": "锁定", "locked_until": row["locked_until"]},
                    after={"account_status": "锁定", "locked_until": row["locked_until"]},
                    result=f"拒绝：锁定中，剩余约 {remaining} 分钟",
                    created_at=now_s,
                    ip_address=ip_address,
                )
                return {
                    "ok": False,
                    "status": 423,
                    "code": "ACCOUNT_LOCKED",
                    "message": f"账号处于锁定期间，拒绝登录；剩余解锁时间约 {remaining} 分钟",
                    "remaining_minutes": remaining,
                    "locked_until": row["locked_until"],
                }

            # ST-33：锁定期满自动恢复，并恢复锁定前的账号状态（避免覆盖黑名单）。
            restored = row["pre_lock_status"] or "正常"
            previous_status = row["account_status"]
            conn.execute(
                """
                UPDATE users
                   SET account_status = ?, pre_lock_status = NULL, locked_until = NULL,
                       failed_login_count = 0
                 WHERE id = ?
                """,
                (restored, uid),
            )
            db.write_audit(
                conn,
                actor_user_id=uid,
                actor_name=row["name"],
                actor_role=audit_role,
                action="账号自动解锁",
                target_type="账号",
                target_id=row["student_no"],
                before={"account_status": previous_status, "failed_login_count": row["failed_login_count"]},
                after={"account_status": restored, "failed_login_count": 0},
                result="成功：锁定期限届满",
                created_at=now_s,
                ip_address=ip_address,
            )
            row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()

        if not check_password_hash(row["password_hash"], password):
            failed_count = int(row["failed_login_count"]) + 1
            threshold = db.get_rule_int(conn, "login_lock_threshold")
            lock_minutes = db.get_rule_int(conn, "lock_duration_minutes")
            before = {
                "failed_login_count": row["failed_login_count"],
                "account_status": row["account_status"],
            }
            if failed_count >= threshold:
                previous_status = row["account_status"]
                pre_lock_status = (
                    previous_status if previous_status in ("正常", "黑名单") else "正常"
                )
                locked_until = now + timedelta(minutes=lock_minutes)
                conn.execute(
                    """
                    UPDATE users
                       SET account_status = '锁定', pre_lock_status = ?,
                           failed_login_count = ?, locked_until = ?
                     WHERE id = ?
                    """,
                    (pre_lock_status, failed_count, fmt_dt(locked_until), uid),
                )
                db.write_audit(
                    conn,
                    actor_user_id=uid,
                    actor_name=row["name"],
                    actor_role=audit_role,
                    action="登录",
                    target_type="账号",
                    target_id=row["student_no"],
                    before=before,
                    after={
                        "failed_login_count": failed_count,
                        "account_status": "锁定",
                        "locked_until": fmt_dt(locked_until),
                    },
                    result=f"失败：连续失败 {failed_count} 次，达到阈值，账号锁定",
                    created_at=now_s,
                    ip_address=ip_address,
                )
                return {
                    "ok": False,
                    "status": 423,
                    "code": "ACCOUNT_LOCKED",
                    "message": (
                        f"凭证校验失败，连续失败次数达 {failed_count} 次（阈值 {threshold} 次），"
                        f"账号转入「锁定」，自动解锁时间 {fmt_dt(locked_until)}"
                    ),
                    "remaining_minutes": lock_minutes,
                    "locked_until": fmt_dt(locked_until),
                }

            conn.execute(
                "UPDATE users SET failed_login_count = ? WHERE id = ?",
                (failed_count, uid),
            )
            db.write_audit(
                conn,
                actor_user_id=uid,
                actor_name=row["name"],
                actor_role=audit_role,
                action="登录",
                target_type="账号",
                target_id=row["student_no"],
                before=before,
                after={
                    "failed_login_count": failed_count,
                    "account_status": row["account_status"],
                },
                result=f"失败：凭证错误，累计 {failed_count} / {threshold}",
                created_at=now_s,
                ip_address=ip_address,
            )
            return {
                "ok": False,
                "status": 401,
                "code": "INVALID_CREDENTIALS",
                "message": (
                    f"学号或密码错误；连续失败 {failed_count} / {threshold}，"
                    "未达阈值时账号状态保持不变"
                ),
            }

        # 成功登录：清零连续失败计数，锁定状态此前已按 ST-33 恢复。
        db.write_audit(
            conn,
            actor_user_id=uid,
            actor_name=row["name"],
            actor_role=audit_role,
            action="登录",
            target_type="账号",
            target_id=row["student_no"],
            before={
                "failed_login_count": row["failed_login_count"],
                "account_status": row["account_status"],
            },
            after={"failed_login_count": 0, "account_status": row["account_status"]},
            result="成功",
            created_at=now_s,
            ip_address=ip_address,
        )
        conn.execute(
            "UPDATE users SET failed_login_count = 0, locked_until = NULL WHERE id = ?",
            (uid,),
        )
        return {"ok": True, "user": public_user(row)}


# ---------------------------------------------------------------------------
# 座位查询：FR-06 / AC-06-01
# ---------------------------------------------------------------------------


def _optional_int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw in (None, ""):
        return None
    try:
        return int(raw)
    except ValueError:
        raise ApiError(400, "INVALID_FILTER", f"筛选参数 {name} 必须为整数")


def _free_time_ranges(
    open_from: time_cls,
    open_to: time_cls,
    reservations: list[sqlite3.Row],
) -> list[dict]:
    """把某座位某日的空档拆成连续可预约区间。"""
    cursor = open_from
    result: list[dict] = []
    for reservation in sorted(reservations, key=lambda item: item["start_time"]):
        try:
            start = parse_hm(reservation["start_time"])
            end = parse_hm(reservation["end_time"])
        except ValueError:
            continue
        if end <= cursor:
            continue
        if start > cursor:
            result.append({"start": hm_text(cursor), "end": hm_text(min(start, open_to))})
        cursor = max(cursor, end)
        if cursor >= open_to:
            break
    if cursor < open_to:
        result.append({"start": hm_text(cursor), "end": hm_text(open_to)})
    return [item for item in result if item["start"] < item["end"]]


def query_seats(filters: dict) -> list[dict]:
    """按楼栋、自习室、区域、日期、时段、座位类型查询座位（AC-06-01）。"""
    conn = db.get_db()
    clauses = ["1 = 1"]
    params: list[object] = []
    if filters.get("building"):
        clauses.append("r.building = ?")
        params.append(filters["building"])
    if filters.get("room_id") is not None:
        clauses.append("r.id = ?")
        params.append(filters["room_id"])
    if filters.get("zone_id") is not None:
        clauses.append("z.id = ?")
        params.append(filters["zone_id"])
    if filters.get("zone_type"):
        clauses.append("z.zone_type = ?")
        params.append(filters["zone_type"])
    if filters.get("seat_type"):
        clauses.append("s.seat_type = ?")
        params.append(filters["seat_type"])

    rows = conn.execute(
        f"""
        SELECT s.*, z.name AS zone_name, z.zone_type AS zone_type,
               z.code AS zone_code, z.sort_order AS zone_sort,
               r.name AS room_name, r.building, r.floor, r.open_from, r.open_to,
               r.status AS room_status
          FROM seats s
          JOIN zones z ON z.id = s.zone_id
          JOIN rooms r ON r.id = s.room_id
         WHERE {' AND '.join(clauses)}
         ORDER BY r.building, r.name, z.sort_order, s.code
        """,
        params,
    ).fetchall()

    reservations_by_seat: dict[int, list[sqlite3.Row]] = {}
    if filters.get("date"):
        for reservation in conn.execute(
            """
            SELECT seat_id, start_time, end_time
              FROM reservations
             WHERE reservation_date = ?
               AND status IN ('待生效', '待签到', '使用中')
             ORDER BY start_time
            """,
            (filters["date"],),
        ).fetchall():
            reservations_by_seat.setdefault(int(reservation["seat_id"]), []).append(reservation)

    slot_start = filters.get("start_time")
    slot_end = filters.get("end_time")
    slot_checked = bool(slot_start and slot_end)
    output: list[dict] = []
    for row in rows:
        seat_enabled = row["status"] != "停用" and bool(row["is_bookable"])
        open_from = parse_hm(row["open_from"])
        open_to = parse_hm(row["open_to"])
        reservations = reservations_by_seat.get(int(row["id"]), [])
        available_slots = (
            _free_time_ranges(open_from, open_to, reservations) if seat_enabled else []
        )

        available_for_slot = None
        if slot_checked:
            start = parse_hm(slot_start)
            end = parse_hm(slot_end)
            available_for_slot = (
                seat_enabled
                and row["room_status"] == "开放"
                and open_from <= start < end <= open_to
                and not any(
                    parse_hm(item["start_time"]) < end
                    and start < parse_hm(item["end_time"])
                    for item in reservations
                )
            )
            if available_for_slot is None:
                available_for_slot = False

        if filters.get("only_available"):
            if slot_checked and not available_for_slot:
                continue
            if not slot_checked and not (seat_enabled and row["status"] == "空闲"):
                continue

        output.append(
            {
                "id": row["id"],
                "code": row["code"],
                "seat_type": row["seat_type"],
                "position": row["position"],
                "current_status": row["status"],
                "is_bookable": bool(row["is_bookable"]),
                "room": {
                    "id": row["room_id"],
                    "name": row["room_name"],
                    "building": row["building"],
                    "floor": row["floor"],
                    "open_from": row["open_from"],
                    "open_to": row["open_to"],
                    "status": row["room_status"],
                },
                "zone": {
                    "id": row["zone_id"],
                    "code": row["zone_code"],
                    "name": row["zone_name"],
                    "type": row["zone_type"],
                },
                "available_for_slot": available_for_slot,
                "available_slots": available_slots,
            }
        )
    return output


# ---------------------------------------------------------------------------
# 预约：FR-03 / AC-03-01—AC-03-05
# ---------------------------------------------------------------------------


def _payload_dict() -> dict:
    return request.get_json(silent=True) or request.form.to_dict(flat=True) or {}


def _required_text(data: dict, *names: str) -> str:
    for name in names:
        value = data.get(name)
        if value not in (None, ""):
            return str(value).strip()
    raise ApiError(400, "MISSING_FIELD", f"缺少必填字段：{names[0]}")


def _seat_snapshot(row: sqlite3.Row) -> dict:
    return {
        "seat_id": row["id"],
        "seat_code": row["code"],
        "seat_status": row["status"],
    }


def create_reservation(user: sqlite3.Row, data: dict) -> dict:
    """创建预约的事务内校验与写入（AC-03-01—05、NFR-05）。

    校验顺序：账号状态 → 有效预约上限 → 时长/时间/开放时间/提前天数 →
    座位状态与时段冲突。并发写入使用 BEGIN IMMEDIATE，并由数据库触发器兜底。
    """
    conn = db.get_db()
    now = get_now()
    now_s = fmt_dt(now)

    seat_raw = _required_text(data, "seat_id")
    try:
        seat_id = int(seat_raw)
    except ValueError:
        raise ApiError(400, "INVALID_FIELD", "seat_id 必须为整数")

    with db.immediate_transaction(conn):
        user_row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        if user_row is None:
            raise ApiError(401, "UNAUTHORIZED", "登录账号不存在，请重新登录")

        # BR-13：黑名单禁止新预约；教学模拟确认 Q-05 仅禁止新建，不影响已有预约。
        active_blacklist = conn.execute(
            """
            SELECT * FROM blacklists
             WHERE user_id = ? AND status = '生效中' AND expires_at > ?
             ORDER BY expires_at DESC LIMIT 1
            """,
            (user_row["id"], now_s),
        ).fetchone()
        if user_row["account_status"] == "黑名单" or active_blacklist is not None:
            until_text = (
                active_blacklist["expires_at"]
                if active_blacklist is not None
                else user_row["blacklist_until"]
            )
            remaining_text = ""
            if until_text:
                try:
                    remaining_text = f"，剩余解除时间约 {minutes_until(now, parse_dt(until_text))} 分钟"
                except ValueError:
                    remaining_text = ""
            raise ApiError(
                409,
                "BLACKLISTED",
                f"账号处于黑名单期间，禁止发起新预约{remaining_text}（BR-13）",
            )

        # BR-04：同时有效预约上限；上限从 rule_params 读取，不在路由硬编码。
        max_active = db.get_rule_int(conn, "max_active_reservations")
        active_count = conn.execute(
            """
            SELECT COUNT(*) AS n FROM reservations
             WHERE user_id = ? AND status IN ('待生效', '待签到', '使用中')
            """,
            (user_row["id"],),
        ).fetchone()["n"]
        if active_count >= max_active:
            raise ApiError(
                409,
                "ACTIVE_RESERVATION_LIMIT",
                f"当前已持有 {active_count} 条有效预约，达到上限 {max_active} 个（BR-04）",
            )

        date_text = _required_text(data, "reservation_date", "date")
        start_text = _required_text(data, "start_time", "start")
        end_text = _required_text(data, "end_time", "end")
        try:
            reservation_date = parse_date(date_text)
            start_time = parse_hm(start_text)
            end_time = parse_hm(end_text)
        except ValueError as exc:
            raise ApiError(400, "INVALID_TIME", str(exc))

        start_dt = datetime.combine(reservation_date, start_time)
        end_dt = datetime.combine(reservation_date, end_time)
        if end_dt <= start_dt:
            raise ApiError(400, "INVALID_TIME_RANGE", "结束时刻必须晚于开始时刻（BR-05）")
        if start_dt < now:
            raise ApiError(409, "START_IN_PAST", "预约开始时刻不得早于服务端当前时间")

        min_duration = db.get_rule_int(conn, "min_duration_minutes")
        max_duration = db.get_rule_int(conn, "max_duration_minutes")
        duration = minutes_between(start_time, end_time)
        if duration < min_duration or duration > max_duration:
            raise ApiError(
                409,
                "DURATION_OUT_OF_RANGE",
                f"单次预约时长须在 {min_duration}—{max_duration} 分钟之间，当前 {duration} 分钟（BR-05）",
            )

        seat_row = conn.execute(
            """
            SELECT s.*, z.name AS zone_name, z.zone_type,
                   r.name AS room_name, r.building, r.floor,
                   r.open_from, r.open_to, r.status AS room_status
              FROM seats s
              JOIN zones z ON z.id = s.zone_id
              JOIN rooms r ON r.id = s.room_id
             WHERE s.id = ?
            """,
            (seat_id,),
        ).fetchone()
        if seat_row is None:
            raise ApiError(404, "SEAT_NOT_FOUND", "目标座位不存在")

        open_from = parse_hm(seat_row["open_from"])
        open_to = parse_hm(seat_row["open_to"])
        if seat_row["room_status"] != "开放":
            raise ApiError(409, "ROOM_CLOSED", "目标自习室当前未开放（BR-03）")
        if start_time < open_from or end_time > open_to:
            raise ApiError(
                409,
                "OUTSIDE_OPEN_HOURS",
                f"所选时段超出开放时间 {seat_row['open_from']}—{seat_row['open_to']}（BR-03）",
            )

        advance_days = db.get_rule_int(conn, "advance_booking_days")
        days_ahead = (reservation_date - now.date()).days
        if days_ahead > advance_days:
            raise ApiError(
                409,
                "ADVANCE_LIMIT",
                f"最多可提前 {advance_days} 天预约，当前选择提前 {days_ahead} 天（BR-06）",
            )

        if seat_row["status"] == "停用" or not bool(seat_row["is_bookable"]):
            raise ApiError(409, "SEAT_DISABLED", "该座位处于停用状态，暂不可预约（BR-23、ST-10）")

        conflict = conn.execute(
            """
            SELECT id FROM reservations
             WHERE seat_id = ? AND reservation_date = ?
               AND status IN ('待生效', '待签到', '使用中')
               AND start_time < ? AND ? < end_time
             LIMIT 1
            """,
            (seat_id, date_text, end_text, start_text),
        ).fetchone()
        if conflict is not None:
            raise ApiError(
                409,
                "SEAT_TIME_CONFLICT",
                "座位状态已变化：该座位在所选时段已被预约，请刷新可选列表（AC-03-05）",
            )

        reservation_no = (
            "RS" + reservation_date.strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6].upper()
        )
        before_seat_status = seat_row["status"]
        try:
            cursor = conn.execute(
                """
                INSERT INTO reservations
                    (reservation_no, user_id, seat_id, room_id, zone_id,
                     reservation_date, start_time, end_time, status, source,
                     created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, '待生效', '学生自助', ?, ?)
                """,
                (
                    reservation_no,
                    user_row["id"],
                    seat_id,
                    seat_row["room_id"],
                    seat_row["zone_id"],
                    date_text,
                    hm_text(start_time),
                    hm_text(end_time),
                    user_row["id"],
                    now_s,
                ),
            )
        except sqlite3.IntegrityError as exc:
            if "SEAT_TIME_CONFLICT" in str(exc):
                raise ApiError(
                    409,
                    "SEAT_TIME_CONFLICT",
                    "座位状态已变化：该座位在所选时段已被预约，请刷新可选列表（AC-03-05）",
                )
            raise

        reservation_id = int(cursor.lastrowid)
        new_seat_status = "已预约" if before_seat_status == "空闲" else before_seat_status
        if new_seat_status != before_seat_status:
            conn.execute("UPDATE seats SET status = ? WHERE id = ?", (new_seat_status, seat_id))

        early = db.get_rule_int(conn, "checkin_early_minutes")
        late = db.get_rule_int(conn, "checkin_late_minutes")
        checkin_start = (start_dt - timedelta(minutes=early)).strftime("%H:%M")
        checkin_end = (start_dt + timedelta(minutes=late)).strftime("%H:%M")
        notification_content = (
            f"预约单 {reservation_no} 已创建：{seat_row['room_name']} {seat_row['code']}，"
            f"{date_text} {hm_text(start_time)}—{hm_text(end_time)}；"
            f"签到窗口 {checkin_start}—{checkin_end}。"
        )
        notification_cursor = conn.execute(
            """
            INSERT INTO notifications
                (user_id, notification_type, title, content, created_at, delivery_result)
            VALUES (?, '预约成功', '预约成功通知', ?, ?, '系统内消息已送达')
            """,
            (user_row["id"], notification_content, now_s),
        )

        db.write_audit(
            conn,
            actor_user_id=user_row["id"],
            actor_name=user_row["name"],
            actor_role=role_label(user_row["role"]),
            action="提交预约",
            target_type="预约单",
            target_id=reservation_no,
            before={"reservation": None, "seat_status": before_seat_status},
            after={
                "reservation_no": reservation_no,
                "status": "待生效",
                "seat_id": seat_id,
                "seat_status": new_seat_status,
                "reservation_date": date_text,
                "start_time": hm_text(start_time),
                "end_time": hm_text(end_time),
            },
            result="成功",
            created_at=now_s,
            ip_address=request.remote_addr,
        )

        return {
            "id": reservation_id,
            "reservation_no": reservation_no,
            "seat_id": seat_id,
            "seat_code": seat_row["code"],
            "room_name": seat_row["room_name"],
            "zone_name": seat_row["zone_name"],
            "reservation_date": date_text,
            "start_time": hm_text(start_time),
            "end_time": hm_text(end_time),
            "status": "待生效",
            "source": "学生自助",
            "seat_status": new_seat_status,
            "notification": {
                "id": int(notification_cursor.lastrowid),
                "type": "预约成功",
                "title": "预约成功通知",
                "content": notification_content,
                "delivery_result": "系统内消息已送达",
            },
        }


def record_reservation_failure(user: sqlite3.Row, data: dict, error: ApiError) -> None:
    """预约失败也写审计，保证无副作用但可追溯（FR-14）。"""
    conn = db.get_db()
    now_s = fmt_dt(get_now())
    target_id = str(data.get("seat_id", "未知"))
    try:
        with db.immediate_transaction(conn):
            db.write_audit(
                conn,
                actor_user_id=user["id"],
                actor_name=user["name"],
                actor_role=role_label(user["role"]),
                action="提交预约",
                target_type="座位",
                target_id=target_id,
                before={"reservation": None},
                after={"reservation": None},
                result=f"拒绝：{error.message}",
                created_at=now_s,
                ip_address=request.remote_addr,
            )
    except sqlite3.Error:
        # 审计失败不覆盖原始业务拒绝原因；错误已由应用日志/响应体现。
        pass


# ---------------------------------------------------------------------------
# 取消预约：FR-04 / AC-04-01、AC-04-02
# ---------------------------------------------------------------------------


def reservation_row_to_dict(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "reservation_no": row["reservation_no"],
        "seat_id": row["seat_id"],
        "seat_code": row["seat_code"] if "seat_code" in row.keys() else None,
        "room_name": row["room_name"] if "room_name" in row.keys() else None,
        "reservation_date": row["reservation_date"],
        "start_time": row["start_time"],
        "end_time": row["end_time"],
        "status": row["status"],
        "source": row["source"],
        "created_at": row["created_at"],
        "cancelled_at": row["cancelled_at"],
    }


def list_my_reservations(user_id: int) -> list[dict]:
    conn = db.get_db()
    rows = conn.execute(
        """
        SELECT r.*, s.code AS seat_code, ro.name AS room_name
          FROM reservations r
          JOIN seats s ON s.id = r.seat_id
          JOIN rooms ro ON ro.id = r.room_id
         WHERE r.user_id = ?
         ORDER BY r.reservation_date DESC, r.start_time DESC, r.id DESC
        """,
        (user_id,),
    ).fetchall()
    return [reservation_row_to_dict(row) for row in rows]


def cancel_reservation(user: sqlite3.Row, reservation_id: int) -> dict:
    """取消本人且尚未开始的预约；开始后拒绝（AC-04-01、AC-04-02）。"""
    conn = db.get_db()
    now = get_now()
    now_s = fmt_dt(now)
    with db.immediate_transaction(conn):
        row = conn.execute(
            """
            SELECT r.*, s.code AS seat_code, s.status AS seat_status,
                   s.is_bookable AS seat_bookable, ro.name AS room_name
              FROM reservations r
              JOIN seats s ON s.id = r.seat_id
              JOIN rooms ro ON ro.id = r.room_id
             WHERE r.id = ?
            """,
            (reservation_id,),
        ).fetchone()
        if row is None:
            raise ApiError(404, "RESERVATION_NOT_FOUND", "预约单不存在")
        if int(row["user_id"]) != int(user["id"]):
            raise ApiError(403, "FORBIDDEN", "越权：只能取消本人的预约（NFR-07）")
        if row["status"] not in ("待生效", "待签到"):
            raise ApiError(
                409,
                "NOT_CANCELLABLE",
                f"预约单当前状态为「{row['status']}」，不可取消",
            )

        start_dt = datetime.combine(
            parse_date(row["reservation_date"]), parse_hm(row["start_time"])
        )
        if now >= start_dt:
            raise ApiError(
                409,
                "CANCEL_WINDOW_CLOSED",
                f"已过可取消时间：预约开始时刻为 {row['reservation_date']} {row['start_time']}（BR-10）",
            )

        conn.execute(
            """
            UPDATE reservations
               SET status = '已取消', cancelled_at = ?, cancel_reason = '学生主动取消'
             WHERE id = ?
            """,
            (now_s, reservation_id),
        )
        remaining = conn.execute(
            """
            SELECT COUNT(*) AS n FROM reservations
             WHERE seat_id = ? AND id <> ?
               AND status IN ('待生效', '待签到', '使用中')
            """,
            (row["seat_id"], reservation_id),
        ).fetchone()["n"]
        if row["seat_status"] != "停用":
            new_seat_status = "已预约" if remaining else "空闲"
            conn.execute(
                "UPDATE seats SET status = ? WHERE id = ?",
                (new_seat_status, row["seat_id"]),
            )
        else:
            new_seat_status = "停用"

        db.write_audit(
            conn,
            actor_user_id=user["id"],
            actor_name=user["name"],
            actor_role=role_label(user["role"]),
            action="取消预约",
            target_type="预约单",
            target_id=row["reservation_no"],
            before={
                "reservation_status": row["status"],
                "seat_status": row["seat_status"],
            },
            after={
                "reservation_status": "已取消",
                "seat_status": new_seat_status,
                "cancelled_at": now_s,
            },
            result="成功",
            created_at=now_s,
            ip_address=request.remote_addr,
        )
        return {
            "id": reservation_id,
            "reservation_no": row["reservation_no"],
            "status": "已取消",
            "seat_id": row["seat_id"],
            "seat_code": row["seat_code"],
            "seat_status": new_seat_status,
            "cancelled_at": now_s,
            "violation_created": False,
        }


def record_cancel_failure(user: sqlite3.Row, reservation_id: int, error: ApiError) -> None:
    conn = db.get_db()
    now_s = fmt_dt(get_now())
    try:
        with db.immediate_transaction(conn):
            db.write_audit(
                conn,
                actor_user_id=user["id"],
                actor_name=user["name"],
                actor_role=role_label(user["role"]),
                action="取消预约",
                target_type="预约单",
                target_id=str(reservation_id),
                before={"reservation_status": None},
                after={"reservation_status": None},
                result=f"拒绝：{error.message}",
                created_at=now_s,
                ip_address=request.remote_addr,
            )
    except sqlite3.Error:
        pass


# ---------------------------------------------------------------------------
# 页面与 API 路由
# ---------------------------------------------------------------------------


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if app.config.get("NOW_PROVIDER") is None:
        app.config["NOW_PROVIDER"] = lambda: datetime.now()
    app.json.ensure_ascii = False
    db.init_app(app)

    with app.app_context():
        db.init_db()
        seed_database(now=app.config["NOW_PROVIDER"]())

    @app.before_request
    def load_current_user():
        g.user = None
        if request.endpoint == "static":
            return
        user_id = session.get("user_id")
        if user_id is None:
            return
        row = db.get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            session.clear()
        else:
            g.user = row

    @app.context_processor
    def inject_globals():
        return {
            "current_user": g.get("user"),
            "role_labels": ROLE_LABELS,
        }

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        if wants_json():
            return (
                jsonify({"error": {"code": error.code, "message": error.message}}),
                error.status,
            )
        return (
            render_template(
                "error.html",
                status_code=error.status,
                title="请求未完成",
                message=error.message,
            ),
            error.status,
        )

    @app.errorhandler(404)
    def not_found(_error):
        if wants_json():
            return jsonify({"error": {"code": "NOT_FOUND", "message": "资源不存在"}}), 404
        return render_template("error.html", status_code=404, title="页面不存在", message="请求的页面不存在"), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        if wants_json():
            return jsonify({"error": {"code": "METHOD_NOT_ALLOWED", "message": "请求方法不允许"}}), 405
        return render_template("error.html", status_code=405, title="方法不允许", message="请求方法不允许"), 405

    @app.errorhandler(500)
    def internal_error(_error):
        if wants_json():
            return jsonify({"error": {"code": "INTERNAL_ERROR", "message": "服务器处理失败，请稍后重试"}}), 500
        return render_template("error.html", status_code=500, title="服务器错误", message="服务器处理失败，请稍后重试"), 500

    @app.get("/")
    def index():
        """登录后按角色进入工作台（FR-01、AC-01-01、AC-01-02）。"""
        if g.user is None:
            return redirect(url_for("login"))
        return redirect(home_for_role(g.user["role"]))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        """模拟 SSO 登录；会话与锁定判定（AC-01-01、AC-01-02、AC-01-04）。"""
        if request.method == "GET":
            if g.user is not None:
                return redirect(home_for_role(g.user["role"]))
            return render_template("login.html")

        data = request.get_json(silent=True) if request.is_json else request.form
        data = data or {}
        student_no = str(data.get("student_no") or data.get("username") or "").strip()
        password = str(data.get("password") or "")
        if not student_no or not password:
            message = "学号与密码均为必填项"
            if request.is_json:
                return jsonify({"error": {"code": "MISSING_FIELD", "message": message}}), 400
            flash(message, "error")
            return render_template("login.html"), 400

        result = authenticate_user(student_no, password, request.remote_addr)
        if not result["ok"]:
            if request.is_json:
                payload = {
                    "error": {"code": result["code"], "message": result["message"]},
                }
                if "remaining_minutes" in result:
                    payload["remaining_minutes"] = result["remaining_minutes"]
                if "locked_until" in result:
                    payload["locked_until"] = result["locked_until"]
                return jsonify(payload), result["status"]
            flash(result["message"], "error")
            return render_template("login.html"), result["status"]

        session.clear()
        session.permanent = True
        session["user_id"] = result["user"]["id"]
        session["role"] = result["user"]["role"]
        session["last_active_at"] = fmt_dt(get_now())
        if request.is_json:
            return jsonify(
                {
                    "message": "登录成功",
                    "user": result["user"],
                    "redirect": home_for_role(result["user"]["role"]),
                }
            )
        return redirect(home_for_role(result["user"]["role"]))

    @app.post("/logout")
    def logout():
        session.clear()
        if wants_json():
            return jsonify({"message": "已退出登录"})
        flash("已退出登录", "info")
        return redirect(url_for("login"))

    @app.get("/student")
    @role_required("student")
    def student_home():
        """学生工作台；只呈现学生入口（AC-01-01）。"""
        conn = db.get_db()
        active_count = conn.execute(
            """
            SELECT COUNT(*) AS n FROM reservations
             WHERE user_id = ? AND status IN ('待生效', '待签到', '使用中')
            """,
            (g.user["id"],),
        ).fetchone()["n"]
        notifications = conn.execute(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 5",
            (g.user["id"],),
        ).fetchall()
        return render_template(
            "student_home.html",
            active_count=active_count,
            notifications=notifications,
        )

    @app.get("/seats")
    @login_required
    def seats_page():
        """座位查询页；所有已登录角色可读（权限矩阵第 3 行）。"""
        conn = db.get_db()
        rooms = conn.execute("SELECT * FROM rooms WHERE status = '开放' ORDER BY id").fetchall()
        zones = conn.execute(
            """
            SELECT z.*, r.name AS room_name FROM zones z
              JOIN rooms r ON r.id = z.room_id ORDER BY r.id, z.sort_order
            """
        ).fetchall()
        default_date = (get_now().date() + timedelta(days=1)).isoformat()
        return render_template(
            "seats.html",
            rooms=rooms,
            zones=zones,
            default_date=default_date,
            can_book=g.user["role"] == "student",
        )

    @app.get("/reservations")
    @role_required("student")
    def reservations_page():
        """学生本人预约列表与取消入口（FR-06、FR-04）。"""
        return render_template(
            "reservations.html",
            reservations=list_my_reservations(g.user["id"]),
        )

    @app.get("/admin")
    @role_required("admin")
    def admin_home():
        """管理员工作台；呈现管理入口，实际功能按后续 Sprint 分批实现（AC-01-02）。"""
        conn = db.get_db()
        seat_count = conn.execute("SELECT COUNT(*) AS n FROM seats").fetchone()["n"]
        return render_template("admin_home.html", seat_count=seat_count)

    @app.get("/api/me")
    @login_required
    def api_me():
        return jsonify({"user": public_user(g.user)})

    @app.get("/api/seats")
    @login_required
    def api_seats():
        """座位查询 API（FR-06、AC-06-01）。"""
        date_text = request.args.get("date", "").strip() or None
        start_text = request.args.get("start", "").strip() or None
        end_text = request.args.get("end", "").strip() or None
        if date_text:
            try:
                parse_date(date_text)
            except ValueError:
                raise ApiError(400, "INVALID_DATE", "date 格式应为 YYYY-MM-DD")
        if bool(start_text) != bool(end_text):
            raise ApiError(400, "INVALID_TIME_RANGE", "start 与 end 必须同时提供")
        if start_text and not date_text:
            raise ApiError(400, "MISSING_DATE", "按时段查询时必须同时提供 date")
        if start_text:
            try:
                start_time = parse_hm(start_text)
                end_time = parse_hm(end_text)
            except ValueError as exc:
                raise ApiError(400, "INVALID_TIME", str(exc))
            if end_time <= start_time:
                raise ApiError(400, "INVALID_TIME_RANGE", "end 必须晚于 start")

        filters = {
            "building": request.args.get("building", "").strip() or None,
            "room_id": _optional_int_arg("room_id"),
            "zone_id": _optional_int_arg("zone_id"),
            "zone_type": request.args.get("zone_type", "").strip() or None,
            "seat_type": request.args.get("seat_type", "").strip() or None,
            "date": date_text,
            "start_time": start_text,
            "end_time": end_text,
            "only_available": request.args.get("only_available", "").lower()
            in ("1", "true", "yes"),
        }
        seats = query_seats(filters)
        return jsonify(
            {
                "filters": filters,
                "count": len(seats),
                "seats": seats,
                "note": (
                    "current_status 是座位当前展示状态；available_for_slot 是所查日期/时段"
                    "是否可预约；available_slots 是所查日期内的连续空档。"
                ),
            }
        )

    @app.post("/api/reservations")
    @role_required("student")
    def api_create_reservation():
        """提交预约；仅学生角色可用（FR-03、AC-03-01—05）。"""
        data = _payload_dict()
        try:
            reservation = create_reservation(g.user, data)
        except ApiError as error:
            record_reservation_failure(g.user, data, error)
            raise
        return jsonify({"message": "预约成功", "reservation": reservation}), 201

    @app.get("/api/reservations/my")
    @role_required("student")
    def api_my_reservations():
        """仅返回本人预约（FR-06、NFR-07）。"""
        return jsonify({"reservations": list_my_reservations(g.user["id"])})

    @app.post("/api/reservations/<int:reservation_id>/cancel")
    @role_required("student")
    def api_cancel_reservation(reservation_id: int):
        """取消本人预约；开始后拒绝（AC-04-01、AC-04-02）。"""
        try:
            result = cancel_reservation(g.user, reservation_id)
        except ApiError as error:
            record_cancel_failure(g.user, reservation_id, error)
            raise
        return jsonify({"message": "取消成功", "reservation": result})

    @app.post("/api/admin/manual-violation")
    @role_required("admin")
    def api_admin_manual_violation_placeholder():
        """管理类受保护端点（仅用于 Sprint 1 权限校验）。

        手动违约登记属于 FR-07、AC-07-03，后续 Sprint 实现；本版先确保
        学生直接请求被服务端拒绝（AC-01-03）。
        """
        raise ApiError(
            501,
            "NOT_IMPLEMENTED",
            "手动违约登记属于后续 Sprint；本版仅验证管理员权限边界",
        )

    return app


app = create_app()


if __name__ == "__main__":
    # 每个版本使用独立端口与独立数据库（版本管理规则第 6、7 条）。
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=False)
