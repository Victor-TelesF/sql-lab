"""Two competing transfer routes, with a weekly surge at the main hub."""
from .common import number, timestamp

VERSION = 1
SCALES = {name: {"networks": n, "days": 28} for name, n in
          (("small", 1), ("medium", 16), ("large", 128))}
ROLES = ("origin", "hub", "relay", "destination")
EDGES = ((0, 1, 40), (1, 3, 50), (0, 2, 60), (2, 3, 65))
# Leg, departure UTC in minutes, running time before variation, pallet capacity.
SERVICES = ((0, 420, 60, 24), (1, 540, 60, 12), (1, 840, 60, 12),
            (2, 450, 70, 12), (3, 630, 55, 12))


def nodes(seed, config):
    for n in range(config["networks"]):
        for offset, role in enumerate(ROLES):
            yield 4 * n + offset + 1, n + 1, role


def legs(seed, config):
    for n in range(config["networks"]):
        base = 4 * n + 1
        for index, (origin, destination, km) in enumerate(EDGES):
            yield base + index, base + origin, base + destination, km


def operating_days(config):
    for n in range(config["networks"]):
        for day in range(config["days"]):
            yield n, day, (n * config["days"] + day) * 10 + 1


def departures(seed, n, day, base):
    for slot, (edge, minute, duration, capacity) in enumerate(SERVICES):
        start = day * 1440 + minute
        extra = number(seed, "logistics-runtime", base + slot, 11)
        yield (base + slot, 4 * n + edge + 1, timestamp(start),
               timestamp(start + duration + extra), capacity)


def trips(seed, config):
    for n, day, base in operating_days(config):
        yield from departures(seed, n, day, base)


def consignments(seed, n, day, base):
    # On Thursdays and Fridays two full morning loads request the main hub.
    main_count = 8 if day % 7 in (3, 4) else 3
    phase = number(seed, "logistics-mix", base, 4)
    for index in range(main_count + 1):
        via_relay = index == main_count
        size = (2, 3, 4, 3)[(index + phase) % 4]
        ready = 360 + index * 4 + number(seed, "logistics-release", base + index, 4)
        urgent = index == 0 or via_relay or index >= 6
        shipment = (base + index, 4 * n + 1, 4 * n + 4, timestamp(1440 * day + ready),
                    timestamp(1440 * day + (720 if urgent else 960)), size)
        slots = (3, 4) if via_relay else (0, 1 if index < 4 else 2)
        yield shipment, slots


def shipments(seed, config):
    for n, day, base in operating_days(config):
        for shipment, _ in consignments(seed, n, day, base):
            yield shipment


def events(seed, config):
    for n, day, base in operating_days(config):
        services = list(departures(seed, n, day, base))
        for shipment, slots in consignments(seed, n, day, base):
            for stage, slot in enumerate(slots, 1):
                trip, _, start, end, _ = services[slot]
                yield shipment[0], stage, "load", trip, start, shipment[-1]
                yield shipment[0], stage, "unload", trip, end, shipment[-1]


TABLES = {
    "nodes": (nodes, "node_id, network, role"),
    "legs": (legs, "leg_id, origin_id, destination_id, km"),
    "trips": (trips, "trip_id, leg_id, departs_at, arrives_at, capacity"),
    "shipments": (shipments, "shipment_id, origin_id, destination_id, ready_at, due_at, pallets"),
    "events": (events, "shipment_id, stage, kind, trip_id, occurred_at, pallets"),
}
