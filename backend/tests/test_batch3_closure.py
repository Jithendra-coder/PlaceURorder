from config import get_settings
from services import qr_service
from services.qr_service import destination_url, png, store_url, svg
from services.version_service import _domains


def test_qr_destination_points_customers_to_the_store_ordering_page(monkeypatch):
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://app.placeurorder.test/")
    get_settings.cache_clear()
    try:
        assert store_url("demo") == "https://app.placeurorder.test/order/demo"
        assert destination_url({"slug": "demo"}, {"destination_type": "main_menu"}) == "https://app.placeurorder.test/order/demo"
        assert destination_url({"slug": "demo"}, {"destination_type": "takeaway"}) == "https://app.placeurorder.test/order/demo?order_type=takeaway"
        assert destination_url({"slug": "demo"}, {"destination_type": "table", "table_token": "T 4"}) == "https://app.placeurorder.test/order/demo?table=T%204"
    finally:
        get_settings.cache_clear()


def test_qr_codes_are_real_scannable_matrices_with_quiet_zone():
    url = "https://app.placeurorder.test/order/demo"
    matrix = qr_service._qr(url, box_size=1).get_matrix()
    # Quiet zone of four modules around the code, then the top-left finder pattern starts at (4, 4).
    assert all(not bit for bit in matrix[0]) and all(not row[0] for row in matrix)
    assert matrix[4][4] and matrix[4][10] and matrix[10][4]
    assert len(matrix) == len(matrix[0]) >= 33


def test_qr_outputs_are_svg_and_png():
    assert svg("https://example.test/order/demo").startswith(b"<svg")
    assert png("https://example.test/order/demo").startswith(b"\x89PNG")


def test_version_comparison_is_domain_grouped():
    left = {"business": {"name": "new"}, "products": [{"id": "p1", "name": "new"}]}
    right = {"business": {"name": "old"}, "products": [{"id": "p1", "name": "old"}]}
    domains = {row["key"]: row["changed"] for row in _domains(left, right)}
    assert domains["business"] == 1
    assert domains["products"] == 1


def test_qr_render_handles_timezone_expiry_and_sanitizes_filename(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from uuid import uuid4

    import pytest
    from fastapi import HTTPException

    from schemas import QrCodeCreate
    from services import business_service

    business_id = str(uuid4())
    user_id = uuid4()
    row = {
        "id": str(uuid4()),
        "business_id": business_id,
        "name": 'Table "4"\r\n/VIP',
        "destination_type": "main_menu",
        "active": True,
        "expires_at": (datetime.now(timezone(timedelta(hours=5, minutes=30))) - timedelta(minutes=5)).isoformat(),
    }

    class Client:
        def fetch_one(self, _sql, _params):
            return dict(row)

    monkeypatch.setattr(business_service, "assert_business_access", lambda *_args, **_kwargs: {"id": business_id, "slug": "demo"})

    with pytest.raises(HTTPException) as expired_exc:
        qr_service.render_qr(Client(), uuid4(), user_id, "svg")
    assert expired_exc.value.status_code == 409

    row["expires_at"] = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat().replace("+00:00", "Z")
    data, media_type, filename = qr_service.render_qr(Client(), uuid4(), user_id, "svg")
    assert data.startswith(b"<svg")
    assert media_type == "image/svg+xml"
    assert filename == "Table-4-VIP.svg"

    with pytest.raises(HTTPException) as missing_target:
        qr_service._validate_destination(Client(), {"id": business_id}, QrCodeCreate(name="Latte QR", destination_type="item"))
    assert missing_target.value.status_code == 422

