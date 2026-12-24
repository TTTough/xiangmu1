"""FR-01：登录响应、配置提示和实例密钥。"""
import json
import secrets

from app import create_app


def test_signing_key_default_and_overrides(tmp_path, monkeypatch):
    settings = {"TESTING": True, "DATABASE": str(tmp_path / "test.db")}
    monkeypatch.delenv("ZXSS_SECRET_KEY", raising=False)
    first = create_app(settings)
    second = create_app(settings)
    assert first.secret_key and second.secret_key
    assert first.secret_key != second.secret_key

    configured = secrets.token_hex(32)
    monkeypatch.setenv("ZXSS_SECRET_KEY", configured)
    assert create_app(settings).secret_key == configured
    explicit = secrets.token_hex(32)
    assert create_app({**settings, "SECRET_KEY": explicit}).secret_key == explicit


def test_success_reports_reset_count_but_audit_records_previous_count(
    client, login_as, db_query
):
    assert login_as(client, password="invalid").status_code == 401
    response = login_as(client)
    assert response.status_code == 200
    user = response.get_json()["user"]
    assert user["failed_login_count"] == 0
    assert user == client.get("/api/me").get_json()["user"]
    assert "password_hash" not in user
    audit = db_query(
        "SELECT before_json, after_json FROM audit_logs "
        "WHERE action='登录' AND result='成功' ORDER BY id DESC LIMIT 1"
    )[0]
    assert json.loads(audit["before_json"])["failed_login_count"] == 1
    assert json.loads(audit["after_json"])["failed_login_count"] == 0


def test_login_form_tracks_current_lock_rules(client, db_execute):
    db_execute("UPDATE rule_params SET value='2' WHERE param_key='login_lock_threshold'")
    db_execute("UPDATE rule_params SET value='8' WHERE param_key='lock_duration_minutes'")
    for response in (
        client.get("/login"),
        client.post("/login", data={}),
        client.post("/login", data={"student_no": "246003384", "password": "invalid"}),
    ):
        assert "连续失败 2 次账号锁定 8 分钟" in response.get_data(as_text=True)
