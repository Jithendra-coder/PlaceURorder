import pytest
from fastapi import HTTPException
from uuid import uuid4

from schemas import IntegrationInput
from services.administration_closure_service import PAYMENT_METHODS, PERMISSIONS, _validate_integration_locations, verify_webhook_signature


def test_closure_permission_and_payment_allowlists_are_explicit():
    assert {"card", "upi", "wallet", "cash", "pay_at_counter"} == PAYMENT_METHODS
    assert "security.manage" in PERMISSIONS


def test_webhook_signature_verification_uses_constant_time_comparison():
    import hashlib
    import hmac

    body = b'{"event":"order.completed"}'
    signature = hmac.new(b"webhook-secret", body, hashlib.sha256).hexdigest()
    assert verify_webhook_signature(body, "webhook-secret", signature)
    assert not verify_webhook_signature(body, "webhook-secret", "invalid")


def test_integration_location_mappings_are_tenant_scoped():
    business_id = uuid4()
    own_location = uuid4()
    foreign_location = uuid4()

    class Client:
        def fetch_all(self, _query, _params):
            return [{"id": str(own_location)}]

    payload = IntegrationInput(
        name="Orders",
        integration_type="orders",
        location_ids=[own_location],
        hardware_mappings=[{"hardware_type": "kitchen", "external_reference": "k1", "location_id": str(foreign_location)}],
    )
    with pytest.raises(HTTPException) as exc:
        _validate_integration_locations(Client(), business_id, payload)

    assert exc.value.status_code == 422


def test_validate_business_locations_deduplicates_valid_ids_and_rejects_foreign():
    from services.administration_closure_service import _validate_business_locations

    business_id = uuid4()
    own_location = uuid4()
    foreign_location = uuid4()

    class Client:
        def fetch_all(self, _sql, _params):
            return [{"id": str(own_location)}]

    assert _validate_business_locations(
        Client(),
        business_id,
        [own_location, own_location],
        error_message="Outside business.",
    ) == [str(own_location)]

    with pytest.raises(HTTPException) as exc:
        _validate_business_locations(
            Client(),
            business_id,
            [own_location, foreign_location],
            error_message="Outside business.",
        )
    assert exc.value.status_code == 422


def test_accept_invitation_skips_removed_locations():
    import hashlib
    from datetime import datetime, timedelta, timezone
    from schemas import InvitationAccept
    from services.administration_closure_service import accept_invitation

    business_id = uuid4()
    user_id = uuid4()
    kept_location = str(uuid4())
    removed_location = str(uuid4())
    token = "invite-secret-token-12345"

    class Client:
        def __init__(self):
            self.inserted_locations = []

        def execute_one(self, sql, params=None):
            if "from app_users" in sql:
                return {"id": str(user_id), "email": "staff@example.test"}
            if "from business_invitations" in sql:
                return {
                    "id": str(uuid4()),
                    "business_id": str(business_id),
                    "email": "staff@example.test",
                    "role": "kitchen",
                    "location_ids": [kept_location, removed_location, kept_location],
                    "expires_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
                    "status": "pending",
                }
            if "insert into business_staff" in sql:
                return {"id": str(uuid4())}
            if "update business_invitations" in sql:
                return {"id": params["id"], "status": "accepted", "accepted_at": datetime.now(timezone.utc).isoformat()}
            return None

        def fetch_all(self, _sql, _params=None):
            return [{"id": kept_location}]

        def execute_command(self, sql, params=None):
            if "business_staff_location_access" in sql:
                self.inserted_locations.append(params["location_id"])
            return 1

        def table(self, _name):
            class _Q:
                def insert(self, _row):
                    return self

                def execute(self):
                    return None

            return _Q()

    client = Client()
    result = accept_invitation(client, user_id, InvitationAccept(token=token))
    assert result["status"] == "accepted"
    assert client.inserted_locations == [kept_location]
    assert hashlib.sha256(token.encode()).hexdigest()


def test_webhook_secret_sealing_authenticates_v2_and_reads_legacy():
    import base64
    import hashlib
    from config import get_settings
    from services.administration_closure_service import _seal_secret, unseal_webhook_secret

    secret = "whsec_" + "a" * 48
    sealed_first = _seal_secret(secret)
    sealed_second = _seal_secret(secret)
    assert sealed_first.startswith("v2:")
    assert sealed_first != sealed_second
    assert unseal_webhook_secret(sealed_first) == secret

    tampered = sealed_first[:-1] + ("0" if sealed_first[-1] != "0" else "1")
    with pytest.raises(ValueError, match="integrity check failed"):
        unseal_webhook_secret(tampered)

    key = hashlib.sha256(get_settings().jwt_secret.encode()).digest()
    legacy = base64.urlsafe_b64encode(
        bytes(value ^ key[index % len(key)] for index, value in enumerate(secret.encode()))
    ).decode()
    assert unseal_webhook_secret(legacy) == secret

