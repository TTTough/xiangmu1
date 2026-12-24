"""AC-13-02：参数值必须符合类型，且预约时长上下限不能互相矛盾。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest


@pytest.fixture
def sysadmin(client, login_as):
    assert login_as(client, "900000002", "sysadmin123").status_code == 200
    return client


@pytest.mark.parametrize(("key", "value"), [
    ("login_lock_threshold", 2.8),
    ("login_lock_threshold", True),
    ("login_lock_threshold", "2.5"),
    ("availability_target_percent", "NaN"),
    ("availability_target_percent", "Infinity"),
])
def test_no_lossy_or_non_finite_parameter(sysadmin, db_query, key, value):
    sql = "SELECT value, updated_by, updated_at FROM rule_params WHERE param_key=?"
    before = db_query(sql, (key,))
    response = sysadmin.put(f"/api/system/rule-params/{key}", json={"value": value})
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_PARAM_VALUE"
    assert db_query(sql, (key,)) == before
    assert not db_query("SELECT id FROM audit_logs WHERE action='参数变更'")


@pytest.mark.parametrize(("first", "second", "invalid"), [
    ("min_duration_minutes", "max_duration_minutes", 90),
    ("max_duration_minutes", "min_duration_minutes", 100),
])
def test_duration_pair_is_checked_inside_update(sysadmin, db_query, first, second, invalid):
    root = "/api/system/rule-params/"
    assert sysadmin.put(root + first, json={"value": "90"}).status_code == 200
    previous = db_query("SELECT value FROM rule_params WHERE param_key=?", (second,))
    response = sysadmin.put(root + second, json={"value": invalid})
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "PARAM_OUT_OF_RANGE"
    assert "下限" in response.get_json()["error"]["message"]
    assert db_query("SELECT value FROM rule_params WHERE param_key=?", (second,)) == previous
    assert db_query("SELECT target_id FROM audit_logs WHERE action='参数变更'") == [
        {"target_id": first}
    ]


def test_decimal_parameter_retains_valid_fraction(sysadmin, db_query):
    response = sysadmin.put(
        "/api/system/rule-params/availability_target_percent", json={"value": "98.25"}
    )
    assert response.status_code == 200
    assert response.get_json()["param"]["after"] == "98.25"
    assert db_query("SELECT value FROM rule_params WHERE param_no='P-23'")[0]["value"] == "98.25"


def test_concurrent_updates_cannot_invert_limits(app, login_as, db_query):
    barrier = Barrier(2)

    def update(key, value):
        with app.test_client() as client:
            assert login_as(client, "900000002", "sysadmin123").status_code == 200
            barrier.wait(timeout=15)
            return client.put(f"/api/system/rule-params/{key}", json={"value": value})

    with ThreadPoolExecutor(max_workers=2) as pool:
        low = pool.submit(update, "min_duration_minutes", 120)
        high = pool.submit(update, "max_duration_minutes", 60)
        assert sorted([low.result().status_code, high.result().status_code]) == [200, 400]
    limits = db_query(
        "SELECT value FROM rule_params WHERE param_no IN ('P-02', 'P-03') ORDER BY param_no"
    )
    assert [int(row["value"]) for row in limits] in ([30, 60], [120, 240])
    assert len(db_query("SELECT id FROM audit_logs WHERE action='参数变更'")) == 1
