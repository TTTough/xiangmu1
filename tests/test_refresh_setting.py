"""FR-11、FR-13：P-14 在首屏和局部刷新时使用同一数值。"""


def test_analytics_timer_uses_configured_interval(app, login_as):
    admin = app.test_client()
    viewer = app.test_client()
    assert login_as(admin, "900000002", "sysadmin123").status_code == 200
    assert login_as(viewer, "900000003", "logistics123").status_code == 200
    url = "/api/system/rule-params/data_refresh_seconds"
    assert admin.put(url, json={"value": 7}).status_code == 200
    page = viewer.get("/analytics").get_data(as_text=True)
    assert "refreshMs = 7000" in page
    assert "7 秒局部刷新" in page
    assert admin.put(url, json={"value": 12}).status_code == 200
    data = viewer.get("/api/analytics", headers={"X-Auto-Refresh": "1"}).get_json()
    assert data["charts"]["refresh_seconds"] == 12
    assert "refreshMs = 12000" in viewer.get("/analytics").get_data(as_text=True)
