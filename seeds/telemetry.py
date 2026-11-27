from .common import money, number, timestamp


def sensors(seed, config):
    for i in range(1, config["sensors"] + 1):
        yield f"S{i:04}", f"Site-{(i - 1) % 4 + 1}", timestamp(-1440 * 30), money(1500), money(3000)


def readings_raw(seed, config):
    total = config["sensors"] * config["slots"]
    for i in range(1, total + 1):
        sensor = 1 + (i - 1) % config["sensors"]
        slot = (i - 1) // config["sensors"]
        if i % 41 == 0:
            continue
        observed = slot * 15
        temp = 1800 + number(seed, "temperature", i, 1401)
        if i % 59 == 0:
            temp = 99900
        value = None if i % 67 == 0 else money(temp)
        code = "UNKNOWN" if i % 83 == 0 else f"S{sensor:04}"
        battery = 120 if i % 71 == 0 else number(seed, "battery", i, 101)
        delay = number(seed, "delay", i, 181)
        yield i * 2, f"evt-{i:09}", code, timestamp(observed), timestamp(observed + delay), value, battery
        if i % 37 == 0:
            yield i * 2 + 1, f"evt-{i:09}", code, timestamp(observed), timestamp(observed + delay + 3), value, battery


TABLES = {"sensors": sensors, "readings_raw": readings_raw}
