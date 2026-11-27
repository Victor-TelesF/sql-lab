import hashlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal

EPOCH = datetime(2024, 1, 1, tzinfo=timezone.utc)
SCALES = {
    "small": {"customers": 300, "orders": 1200, "sensors": 12, "slots": 800},
    "medium": {"customers": 3000, "orders": 30000, "sensors": 48, "slots": 2500},
    "large": {"customers": 12000, "orders": 300000, "sensors": 120, "slots": 10000},
}


def number(seed, field, key, modulus):
    raw = f"v1:{seed}:{field}:{key}".encode()
    return int.from_bytes(hashlib.blake2b(raw, digest_size=8).digest(), "big") % modulus


def money(cents):
    return Decimal(cents) / 100


def timestamp(minutes):
    return (EPOCH + timedelta(minutes=minutes)).isoformat()
