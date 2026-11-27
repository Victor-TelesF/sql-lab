from .common import number, timestamp

VERSION = 1
SCALES = {
    "small": {"accounts": 204, "events": 20_000},
    "medium": {"accounts": 204, "events": 500_000},
    "large": {"accounts": 204, "events": 4_000_000},
}


def accounts(_seed, config):
    for account_id in range(1, config["accounts"] + 1):
        yield (account_id,)


def events(seed, config):
    for minute in range(config["events"] // 100):
        observed_at = timestamp(minute)
        failure_slot = number(seed, "benchmark-failure", minute, 60)
        tail_start = 4 + (minute % 10) * 20
        for slot in range(100):
            event_id = minute * 100 + slot + 1
            if slot < 60:
                account_id = 1
            elif slot < 75:
                account_id = 2
            elif slot < 80:
                account_id = 3
            else:
                account_id = tail_start + slot - 80

            sample = number(seed, "benchmark-response", event_id, 8064 * 180)
            failed = slot == failure_slot
            latency_ms = 250 + sample % 180 if failed else 20 + sample % 180
            response_bytes = 0 if failed else 128 + sample // 180
            yield event_id, account_id, observed_at, failed, latency_ms, response_bytes


TABLES = {
    "accounts": (accounts, "account_id"),
    "events": (events, "event_id,account_id,observed_at,failed,latency_ms,response_bytes"),
}
