import hashlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal

EPOCH = datetime(2024, 1, 1, tzinfo=timezone.utc)


def number(seed, field, key, modulus):
    raw = f"v1:{seed}:{field}:{key}".encode()
    return int.from_bytes(hashlib.blake2b(raw, digest_size=8).digest(), "big") % modulus


def money(cents):
    return Decimal(cents) / 100


def timestamp(minutes):
    return (EPOCH + timedelta(minutes=minutes)).isoformat()
