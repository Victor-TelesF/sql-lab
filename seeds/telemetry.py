from .common import money, number, timestamp

VERSION = 3
MINUTES_PER_DAY = 1440
SLOT_MINUTES = 15
MAX_DELAY = 1083  # Includes the three minutes between two receipts of an event.


def sensors(seed, config):
    for i in range(1, config["sensors"] + 1):
        yield f"S{i:04}", f"Site-{(i - 1) % 4 + 1}", timestamp(-1440 * 30), money(1500), money(3000)


def ingestion_batches(seed, config):
    last_receipt = (config["slots"] - 1) * SLOT_MINUTES + MAX_DELAY
    for start in range(0, last_receipt + 1, MINUTES_PER_DAY):
        yield batch_at(start), timestamp(start), timestamp(start + MINUTES_PER_DAY)


def batch_at(minutes):
    return minutes // MINUTES_PER_DAY + 1


def thermometry(seed, event, sensor, slot):
    # Lowest near 04:00 UTC and highest near 16:00 UTC.
    distance_from_low = abs((slot + 32) % 96 - 48)
    cycle = 1700 * distance_from_low // 48
    trend = min(150, slot // 16)
    noise = number(seed, "temperature", event, 121) - 60
    temp = 1300 + 20 * ((sensor - 1) % 4) + cycle + trend + noise
    if event % 97 == 0:
        temp += 1300  # A physically valid excursion.
    if event % 59 == 0:
        temp = 99900
    return None if event % 67 == 0 else money(temp)


def lost(event, sensor, slot, slots):
    return (event % 41 == 0 or (sensor == 1 and slot < 4)
            or (sensor == 2 and slot >= slots - 4)
            or (sensor == 3 and 192 <= slot < 216))


def readings_raw(seed, config, *, slot_limit=None):
    sensors = config["sensors"]
    slots = config["slots"]
    generated_slots = slots if slot_limit is None else min(slots, slot_limit)
    for i in range(1, sensors * generated_slots + 1):
        slot, position = divmod(i - 1, sensors)
        sensor = position + 1
        if lost(i, sensor, slot, slots):
            continue

        observed = slot * SLOT_MINUTES
        value = thermometry(seed, i, sensor, slot)
        code = "UNKNOWN" if i % 83 == 0 else f"S{sensor:04}"
        battery = 120 if i % 71 == 0 else number(seed, "battery", i, 101)
        if i % 73 == 0:
            battery = None
        delay = 5 + number(seed, "delay", i, 21 + 20 * (position % 4))
        if i % 47 == 0:
            delay = 360 + number(seed, "late_delay", i, 721)
        crosses_batch = slot == 95 and sensor == 4
        if crosses_batch:
            delay = 14  # The 23:45 observation arrives at 23:59, then at 00:02.

        event = f"evt-{i:09}"
        observed_at = timestamp(observed)
        received = observed + delay
        conflict = i % 53 == 0
        first_id_receipt = received + 3 if conflict and i % 2 == 0 else received
        yield (i * 2, event, code, observed_at, timestamp(first_id_receipt),
               value, battery, batch_at(first_id_receipt))
        if conflict:
            revised_value = money(0) if value is None else value + money(250)
            yield (i * 2 + 1, event, code, observed_at, timestamp(received),
                   revised_value, battery, batch_at(received))
        elif i % 37 == 0 or crosses_batch:
            retry = received + 3
            yield i * 2 + 1, event, code, observed_at, timestamp(retry), value, battery, batch_at(retry)


def reprocessed_receipts(seed, config):
    # A reference replay of the first closed UTC batch. Later batches can be replayed locally.
    replayed_at = timestamp(MINUTES_PER_DAY + 60)
    for ingestion_id, *_, batch_id in readings_raw(seed, config, slot_limit=96):
        if batch_id == 1:
            yield ingestion_id, replayed_at


SCALES = {
    "small": {"sensors": 12, "slots": 800},
    "medium": {"sensors": 48, "slots": 2500},
    "large": {"sensors": 120, "slots": 10000},
}

TABLES = {
    "sensors": (sensors, "sensor_code, site, installed_at, min_temperature, max_temperature"),
    "ingestion_batches": (ingestion_batches, "batch_id, opened_at, closed_at"),
    "readings_raw": (readings_raw, "ingestion_id, source_event_id, sensor_code, observed_at, received_at, temperature_c, battery_pct, batch_id"),
    "reprocessed_receipts": (reprocessed_receipts, "ingestion_id, reprocessed_at"),
}
