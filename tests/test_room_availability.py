"""AC-06-01、BR-03：按日期或时段查询都不能把关闭的房间标为可约。"""
from conftest import make_booking
from sprint2_helpers import get_seat_id


def test_closed_room_does_not_offer_free_slots(client, login_as, db_execute, db_query):
    seat_id = get_seat_id(db_query, "A-01")
    room_id = db_query("SELECT room_id FROM seats WHERE id=?", (seat_id,))[0]["room_id"]
    db_execute("UPDATE rooms SET status='关闭' WHERE id=?", (room_id,))
    assert login_as(client).status_code == 200
    url = f"/api/seats?room_id={room_id}&date=2026-10-17"
    slot = "&start=09:00&end=11:00"
    day = client.get(url).get_json()["seats"]
    assert day and all(s["available_slots"] == [] for s in day)
    assert client.get(url + "&only_available=1").get_json()["count"] == 0
    assert client.get(url + slot + "&only_available=1").get_json()["count"] == 0
    result = client.post("/api/reservations", json=make_booking(seat_id))
    assert result.status_code == 409
    assert result.get_json()["error"]["code"] == "ROOM_CLOSED"
    db_execute("UPDATE rooms SET status='开放' WHERE id=?", (room_id,))
    rooms = client.get(url + slot + "&only_available=1").get_json()["seats"]
    assert any(s["id"] == seat_id and s["available_slots"] for s in rooms)


def test_date_only_filter_uses_that_days_free_slots(client, login_as, db_query):
    assert login_as(client).status_code == 200
    seat_id = get_seat_id(db_query, "A-01")
    assert client.post("/api/reservations", json=make_booking(seat_id)).status_code == 201
    response = client.get("/api/seats?date=2026-10-18&only_available=1")
    seat = next(s for s in response.get_json()["seats"] if s["id"] == seat_id)
    assert seat["current_status"] == "已预约"
    assert seat["available_slots"]
