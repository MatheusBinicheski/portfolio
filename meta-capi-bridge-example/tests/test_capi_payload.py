from app.capi_client import build_event, hash_email, hash_phone
from app.schemas import Postback


def make_postback(**overrides) -> Postback:
    defaults = dict(
        event_id="evt-123",
        event_name="Purchase",
        event_time=1717500000,
        value=199.0,
        currency="USD",
        email="JANE@Example.com",
        phone="+55 (11) 99999-0001",
        fbc="fb.1.1717500000.AbCd",
        fbp="fb.1.1717500000.WxYz",
    )
    defaults.update(overrides)
    return Postback(**defaults)


def test_email_hash_is_lowercased_and_trimmed():
    assert hash_email("JANE@Example.com") == hash_email("jane@example.com")


def test_phone_hash_strips_non_digits():
    assert hash_phone("+55 (11) 99999-0001") == hash_phone("5511999990001")


def test_event_payload_includes_hashed_pii_and_click_ids():
    p = make_postback()
    e = build_event(p)
    assert e["event_id"] == "evt-123"
    assert e["event_name"] == "Purchase"
    assert e["custom_data"] == {"currency": "USD", "value": 199.0}
    user = e["user_data"]
    assert user["em"][0] == hash_email("jane@example.com")
    assert user["ph"][0] == hash_phone("5511999990001")
    assert user["fbc"].startswith("fb.")
    assert user["fbp"].startswith("fb.")


def test_alias_fields_are_normalized():
    raw = {
        "transaction_id": "alias-1",
        "timestamp": 1717500000,
        "amount": 50.0,
        "currency": "BRL",
        "buyer_email": "x@y.com",
    }
    p = Postback.model_validate(raw)
    assert p.event_id == "alias-1"
    assert p.event_time == 1717500000
    assert p.value == 50.0
    assert p.email == "x@y.com"
