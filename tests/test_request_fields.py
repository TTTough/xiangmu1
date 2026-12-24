"""NFR-17、BR-22：错误的请求结构和无效的处置理由。"""
import pytest

from sprint2_helpers import get_seat_id


@pytest.mark.parametrize("payload", ["[1]", "null", "{", '"no"', "true"])
def test_login_needs_a_json_object(client, db_query, payload):
    response = client.post("/login", data=payload, content_type="application/json")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_JSON"
    assert not db_query("SELECT id FROM audit_logs WHERE action='登录'")


def test_invalid_password_type_does_not_count_as_login_failure(client, db_query):
    response = client.post("/login", json={"student_no": "246003384", "password": ["invalid"]})
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_FIELD"
    assert db_query(
        "SELECT failed_login_count FROM users WHERE student_no='246003384'"
    )[0]["failed_login_count"] == 0


def test_invalid_json_is_checked_after_login_and_role(client, login_as, db_query):
    url = "/api/reservations"
    assert client.post(url, json=[1]).status_code == 401
    assert login_as(client).status_code == 200
    assert client.post("/api/admin/reservations", json=[1]).status_code == 403
    response = client.post(url, json=[1])
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_JSON"
    assert not db_query("SELECT id FROM reservations")


@pytest.mark.parametrize("reason", ["  \t　", ["说明"], {"note": "说明"}, False])
def test_disable_requires_real_reason(client, login_as, db_query, reason):
    assert login_as(client, "900000001", "admin123").status_code == 200
    seat_id = get_seat_id(db_query, "A-01")
    response = client.post(f"/api/admin/seats/{seat_id}/disable", json={"reason": reason})
    assert response.status_code == 400
    expected = "MISSING_FIELD" if isinstance(reason, str) else "INVALID_FIELD"
    assert response.get_json()["error"]["code"] == expected
    assert db_query("SELECT status FROM seats WHERE id=?", (seat_id,))[0]["status"] == "空闲"
    assert not db_query("SELECT id FROM audit_logs WHERE action='停用座位'")
