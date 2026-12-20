"""End-to-end tests through the HTTP layer (FastAPI TestClient)."""
import redis

from app.core.redis import get_redis
from app.main import app

BODY = {"tracking_number": "TH001", "sender_name": "Somchai", "receiver_name": "สมหญิง ใจดี", "destination": "กรุงเทพ"}


def create(client, **overrides):
    return client.post("/api/parcels", json={**BODY, **overrides})


def patch(client, parcel_id, status):
    return client.patch(f"/api/parcels/{parcel_id}/status", json={"status": status})


def test_create_returns_201_pending_and_allows_thai(client):
    res = create(client)
    assert res.status_code == 201
    data = res.json()
    assert data["status"] == "PENDING"
    assert data["receiver_name"] == "สมหญิง ใจดี"
    assert data["allowed_next_statuses"] == ["PACKED", "CANCELLED"]


def test_client_cannot_choose_initial_status(client):
    assert create(client, status="DELIVERED").json()["status"] == "PENDING"


def test_empty_fields_return_422_with_field_errors(client):
    res = create(client, sender_name="  ", destination="")
    assert res.status_code == 422
    body = res.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert {e["field"] for e in body["errors"]} == {"sender_name", "destination"}


def test_duplicate_tracking_number_returns_409(client):
    create(client)
    res = create(client)
    assert res.status_code == 409
    assert res.json()["code"] == "DUPLICATE_TRACKING_NUMBER"


def test_list_supports_pagination_and_status_filter(client):
    for i in range(12):
        create(client, tracking_number=f"TH{i:03d}")
    page1 = client.get("/api/parcels?page=1&page_size=5").json()
    assert (page1["total"], page1["total_pages"], len(page1["items"])) == (12, 3, 5)
    assert len(client.get("/api/parcels?page=3&page_size=5").json()["items"]) == 2

    patch(client, page1["items"][0]["id"], "PACKED")
    packed = client.get("/api/parcels?status=PACKED").json()
    assert packed["total"] == 1 and packed["items"][0]["status"] == "PACKED"


def test_list_rejects_bad_params(client):
    assert client.get("/api/parcels?page=0").status_code == 422
    assert client.get("/api/parcels?page_size=101").status_code == 422
    assert client.get("/api/parcels?status=LOST").status_code == 422


def test_get_by_id_and_404(client):
    pid = create(client).json()["id"]
    assert client.get(f"/api/parcels/{pid}").json()["tracking_number"] == "TH001"
    res = client.get("/api/parcels/9999")
    assert res.status_code == 404 and res.json()["code"] == "PARCEL_NOT_FOUND"


def test_get_by_id_is_cached_in_redis_and_invalidated_on_patch(client, fake_redis):
    pid = create(client).json()["id"]
    assert fake_redis.get(f"parcel:{pid}") is None
    client.get(f"/api/parcels/{pid}")
    assert fake_redis.get(f"parcel:{pid}") is not None
    assert 0 < fake_redis.ttl(f"parcel:{pid}") <= 60

    patch(client, pid, "PACKED")
    assert fake_redis.get(f"parcel:{pid}") is None
    assert client.get(f"/api/parcels/{pid}").json()["status"] == "PACKED"


def test_full_happy_path(client):
    pid = create(client).json()["id"]
    for status in ["PACKED", "SHIPPED", "DELIVERED"]:
        res = patch(client, pid, status)
        assert res.status_code == 200 and res.json()["status"] == status


def test_skipping_and_going_back_return_409(client):
    pid = create(client).json()["id"]
    res = patch(client, pid, "SHIPPED")
    assert res.status_code == 409 and res.json()["code"] == "INVALID_TRANSITION"
    patch(client, pid, "PACKED")
    assert patch(client, pid, "PENDING").status_code == 409


def test_cancel_rules(client):
    a = create(client, tracking_number="A1").json()["id"]
    assert patch(client, a, "CANCELLED").status_code == 200

    b = create(client, tracking_number="B1").json()["id"]
    patch(client, b, "PACKED")
    assert patch(client, b, "CANCELLED").status_code == 200

    c = create(client, tracking_number="C1").json()["id"]
    patch(client, c, "PACKED")
    patch(client, c, "SHIPPED")
    assert patch(client, c, "CANCELLED").status_code == 409


def test_final_statuses_cannot_be_changed(client):
    pid = create(client).json()["id"]
    patch(client, pid, "CANCELLED")
    res = patch(client, pid, "PACKED")
    assert res.status_code == 409 and "final" in res.json()["detail"]


def test_patch_unknown_parcel_and_bad_status(client):
    assert patch(client, 9999, "PACKED").status_code == 404
    pid = create(client).json()["id"]
    assert patch(client, pid, "LOST").status_code == 422


class BrokenRedis:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise redis.ConnectionError("redis is down")
        return fail


def test_api_still_works_when_redis_is_down(client):
    app.dependency_overrides[get_redis] = lambda: BrokenRedis()
    pid = create(client).json()["id"]
    assert client.get(f"/api/parcels/{pid}").status_code == 200
    assert patch(client, pid, "PACKED").status_code == 200
    assert client.get(f"/api/parcels/{pid}").json()["status"] == "PACKED"
