"""日期前导零不应影响查座、并发占座和改期。"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from threading import Barrier

import pytest

from conftest import make_booking
from sprint2_helpers import get_seat_id, make_reservation


@pytest.fixture
def seat(clock, db_query):
    clock.value = datetime(2027, 1, 1, 8, 30)
    return get_seat_id(db_query, "A-01")


def test_same_day_concurrent_writes_use_one_date_key(app, login_as, create_user, db_query, seat):
    create_user("246003385")
    barrier = Barrier(2)

    def reserve(student_no, date):
        with app.test_client() as client:
            assert login_as(client, student_no).status_code == 200
            barrier.wait(timeout=15)
            return client.post("/api/reservations", json=make_booking(seat, date))

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(reserve, "246003384", "2027-1-2")
        second = pool.submit(reserve, "246003385", "2027-01-02")
        responses = [first.result(), second.result()]
    assert sorted(r.status_code for r in responses) == [201, 409]
    loser = next(r for r in responses if r.status_code == 409)
    assert loser.get_json()["error"]["code"] == "SEAT_TIME_CONFLICT"
    assert db_query("SELECT reservation_date FROM reservations") == [
        {"reservation_date": "2027-01-02"}
    ]


def test_create_modify_and_filter_use_iso_dates(client, login_as, db_query, seat):
    assert login_as(client).status_code == 200
    response = client.post("/api/reservations", json=make_booking(seat, "2027-1-2"))
    assert response.status_code == 201
    row = db_query("SELECT id, room_id, zone_id, reservation_date FROM reservations")[0]
    assert row["reservation_date"] == "2027-01-02"
    change = make_booking(seat, "2027-1-3")
    change.update(room_id=row["room_id"], zone_id=row["zone_id"])
    assert client.put(f"/api/reservations/{row['id']}", json=change).status_code == 200
    assert db_query("SELECT reservation_date FROM reservations")[0]["reservation_date"] == "2027-01-03"
    result = client.get("/api/reservations?date_from=2027-1-3&date_to=2027-01-03")
    assert result.status_code == 200
    assert result.get_json()["pagination"]["total"] == 1
    slots = client.get("/api/seats?date=2027-1-3&start=09:00&end=11:00").get_json()
    assert slots["filters"]["date"] == "2027-01-03"
    assert next(s for s in slots["seats"] if s["id"] == seat)["available_for_slot"] is False


def test_legacy_short_date_still_occupies_seat(
    client, login_as, db_query, db_execute, create_user, seat
):
    make_reservation(
        db_query, db_execute, user_id=create_user("246003385"), seat_id=seat,
        status="待生效", reservation_date="2027-1-02", start="09:00", end="11:00",
    )
    assert login_as(client).status_code == 200
    slots = client.get("/api/seats?date=2027-01-02&start=09:00&end=11:00").get_json()
    assert next(s for s in slots["seats"] if s["id"] == seat)["available_for_slot"] is False
    conflict = client.post("/api/reservations", json=make_booking(seat, "2027-01-02"))
    assert conflict.status_code == 409
    assert conflict.get_json()["error"]["code"] == "SEAT_TIME_CONFLICT"
    assert db_query("SELECT reservation_date FROM reservations") == [
        {"reservation_date": "2027-1-02"}
    ]
