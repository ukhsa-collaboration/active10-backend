import re

from utils import hashing
from utils.hashing import hash_nhs_number


def test_hash_is_a_stable_sha256_hex_digest():
    digest = hash_nhs_number("1234567890")

    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest == hash_nhs_number("1234567890")
    assert digest != hash_nhs_number("1234567891")


def test_hash_depends_on_the_key(monkeypatch):
    digest = hash_nhs_number("1234567890")
    monkeypatch.setattr(hashing.config, "nhs_number_hash_key", "another-key")

    assert hash_nhs_number("1234567890") != digest
