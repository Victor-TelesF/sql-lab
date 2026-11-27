"""A week of quarter-hour operating intervals, starting on Monday in UTC."""
from .common import number, timestamp

VERSION = 1
SCALES = {scale: {"hosts": hosts} for scale, hosts in
          (("small", 2), ("medium", 16), ("large", 128))}
SLOTS_PER_DAY = 96
SLOTS = 7 * SLOTS_PER_DAY
TIMES = tuple(timestamp(slot * 15) for slot in range(SLOTS + 1))


def hosts(seed, config):
    for host in range(1, config["hosts"] + 1):
        yield host, ("west" if host % 2 else "east"), 4000, 8192


def services(seed, config):
    yield 1, "api"
    yield 2, "ledger"


def allocations(seed, config):
    for host in range(1, config["hosts"] + 1):
        yield 2 * host - 1, host, 1, 2000, 4096
        yield 2 * host, host, 2, 1000, 2048


def outage(service, slot):
    return service == 2 and slot in (3 * SLOTS_PER_DAY + 12, 3 * SLOTS_PER_DAY + 13)


def probes(seed, config):
    for allocation, _, service, _, _ in allocations(seed, config):
        for slot in range(SLOTS):
            yield allocation, TIMES[slot], not outage(service, slot)


def samples(seed, config):
    for allocation, _, service, limit, memory_limit in allocations(seed, config):
        for slot in range(SLOTS):
            if slot == SLOTS_PER_DAY + 9:  # Collector missed Tuesday at 02:15.
                continue
            phase = slot % SLOTS_PER_DAY
            jitter = number(seed, "infra-demand", allocation * SLOTS + slot, 11)
            offered = 24 + jitter + (12 if 32 <= phase < 72 else 0)
            if service == 1 and 48 <= phase < 52:
                offered += 80
            served = min(offered, limit // 20)
            if outage(service, slot):
                served = 0
            cpu = 20 * served
            memory = memory_limit // 3 + 3 * served
            latency = 18 + served // 3 + 6 * (offered - served) if served else None
            yield allocation, TIMES[slot], offered, served, cpu, memory, latency


def incidents(seed, config):
    for allocation, _, service, _, _ in allocations(seed, config):
        if service == 1:
            for day in range(7):
                start = day * SLOTS_PER_DAY + 48
                yield allocation, TIMES[start], TIMES[start + 4], "saturation"
        else:
            start = 3 * SLOTS_PER_DAY + 12
            yield allocation, TIMES[start], TIMES[start + 2], "outage"


TABLES = {
    "hosts": (hosts, "host_id, zone, cpu_mcpu, memory_mib"),
    "services": (services, "service_id, name"),
    "allocations": (allocations, "allocation_id, host_id, service_id, cpu_limit_mcpu, memory_limit_mib"),
    "samples": (samples, "allocation_id, observed_at, offered_rps, served_rps, cpu_mcpu, memory_mib, latency_ms"),
    "probes": (probes, "allocation_id, observed_at, available"),
    "incidents": (incidents, "allocation_id, started_at, ended_at, kind"),
}
