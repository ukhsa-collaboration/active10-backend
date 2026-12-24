import hashlib
import hmac

from utils.base_config import config


def hash_nhs_number(nhs_number: str) -> str:
    """Keyed, so the 10 digit NHS number cannot be recovered by hashing every candidate."""
    return hmac.new(
        config.nhs_number_hash_key.encode(), nhs_number.encode(), hashlib.sha256
    ).hexdigest()
