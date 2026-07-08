from datetime import datetime

from app.utils.ids import new_id
from app.utils.time import utc_now_iso


def test_new_id_uses_prefix_and_hex_suffix() -> None:
    generated = new_id("note")
    prefix, _, suffix = generated.partition("_")
    assert prefix == "note"
    assert len(suffix) == 32
    assert all(char in "0123456789abcdef" for char in suffix)


def test_new_id_is_unique() -> None:
    assert new_id("chunk") != new_id("chunk")


def test_utc_now_iso_is_parseable_and_timezone_aware() -> None:
    value = utc_now_iso()
    parsed = datetime.fromisoformat(value)
    assert parsed.tzinfo is not None
    assert parsed.utcoffset().total_seconds() == 0
