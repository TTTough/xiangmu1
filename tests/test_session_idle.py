"""FR-01、FR-11：服务端空闲时间和数据分析轮询。"""
import pytest


def test_manual_activity_renews_until_exact_configured_deadline(
    client, login_as, clock, db_execute
):
    assert login_as(client).status_code == 200
    db_execute("UPDATE rule_params SET value='5' WHERE param_key='session_idle_minutes'")
    clock.advance(minutes=4)
    assert client.get("/api/me").status_code == 200
    clock.advance(minutes=4)
    assert client.get("/student").status_code == 200
    clock.advance(minutes=5)
    response = client.get("/api/me")
    assert response.status_code == 401
    assert "5 分钟" in response.get_json()["error"]["message"]
    assert client.get("/student").status_code == 302


@pytest.mark.parametrize("value", [None, "bad-date"])
def test_missing_or_invalid_activity_requires_new_login(client, login_as, value):
    assert login_as(client).status_code == 200
    with client.session_transaction() as session:
        if value is None:
            del session["last_active_at"]
        else:
            session["last_active_at"] = value
    assert client.get("/api/me").status_code == 401
    with client.session_transaction() as session:
        assert "user_id" not in session


def test_expired_session_can_open_login_form_directly(client, login_as, clock):
    assert login_as(client).status_code == 200
    clock.advance(minutes=31)
    page = client.get("/login")
    assert page.status_code == 200
    assert 'name="password"' in page.get_data(as_text=True)


def test_logout_requires_session_and_clears_it(client, login_as):
    assert client.post("/logout", json={}).status_code == 401
    assert login_as(client).status_code == 200
    assert client.post("/logout", json={}).status_code == 200
    assert client.get("/api/me").status_code == 401


def test_background_refresh_does_not_renew_but_manual_query_does(client, login_as, clock):
    assert login_as(client, "900000003", "logistics123").status_code == 200
    page = client.get("/analytics").get_data(as_text=True)
    headers = {"X-Auto-Refresh": "1"}
    clock.advance(minutes=20)
    assert client.get("/api/analytics").status_code == 200
    clock.advance(minutes=20)
    poll = client.get("/api/analytics", headers=headers)
    assert poll.status_code == 200
    assert "Set-Cookie" not in poll.headers
    clock.advance(minutes=11)
    assert client.get("/api/analytics", headers=headers).status_code == 401
    assert "X-Auto-Refresh" in page
    assert "clearInterval" in page
