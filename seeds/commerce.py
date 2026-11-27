from bisect import bisect_right
from calendar import monthrange
from itertools import accumulate

from .common import money, number, timestamp

PRODUCTS = 60
VERSION = 3
# Each hundred orders spans the year with a rising baseline and a November peak.
MONTH_ENDS = tuple(accumulate((6, 6, 6, 7, 7, 7, 8, 8, 8, 9, 16, 12)))
MONTH_DAYS = tuple(monthrange(2024, m)[1] for m in range(1, 13))
MONTH_STARTS = (0, *accumulate(MONTH_DAYS))


def order_minute(seed, order_id):
    block, slot = divmod(order_id - 1, 100)
    # Keep a split-month refund in every profile. Rotate the whole first block
    # so that order 22 belongs to December without changing monthly volumes.
    offset = 78 if block == 0 else number(seed, "calendar", block, 100)
    slot = (slot + offset) % 100
    month = bisect_right(MONTH_ENDS, slot)
    if order_id == 22:
        return (MONTH_STARTS[12] - 7) * 1440 + number(seed, "year_end", order_id, 7 * 1440)
    return MONTH_STARTS[month] * 1440 + number(seed, "ordered", order_id, MONTH_DAYS[month] * 1440)


def buyer(seed, order_id, config):
    population = config["customers"]
    frequent = config["orders"] // 1000
    regular = population // 5
    prospects = population // 100
    active = population * 9 // 10
    # Cancelled enquiries reach prospects who never complete a purchase.
    if order_id % 65 == 0:
        return active - prospects + 1 + number(seed, "prospect", order_id, prospects)
    if order_id % 10 == 0:
        return 1 + number(seed, "frequent", order_id, frequent)
    if order_id % 10 <= 4:
        return frequent + 1 + number(seed, "regular", order_id, regular)
    occasional = active - prospects - frequent - regular
    return frequent + regular + 1 + number(seed, "occasional", order_id, occasional)


def catalog(seed, product_id):
    price = 1000 + number(seed, "price", product_id, 29001)
    cost = price * (35 + number(seed, "cost", product_id, 36)) // 100
    return price, cost


def order(seed, order_id, config):
    customer = buyer(seed, order_id, config)
    minute = order_minute(seed, order_id)
    status = "cancelled" if order_id % 13 == 0 else "pending" if order_id % 17 == 0 else "completed"
    channel = ("web", "app", "partner")[number(seed, "channel", order_id, 3)]
    delivered = timestamp(minute + 1440 * (1 + number(seed, "delivery", order_id, 9))) if status == "completed" else None
    return (order_id, customer, timestamp(minute), status, channel, timestamp(minute + 5 * 1440), delivered), minute


def items(seed, order_id):
    for line in range(1, 2 + number(seed, "lines", order_id, 4)):
        key = order_id * 10 + line
        product = 1 + number(seed, "product", key, PRODUCTS)
        price, cost = catalog(seed, product)
        quantity = 1 + number(seed, "quantity", key, 4)
        discount = price * quantity * number(seed, "discount", key, 21) // 100
        yield order_id, line, product, quantity, money(price), money(cost), money(discount)


def customers(seed, config):
    for i in range(1, config["customers"] + 1):
        yield i, timestamp(-1440 * (1 + number(seed, "registered", i, 180))), ("N", "NE", "CO", "SE", "S")[number(seed, "region", i, 5)], ("organic", "paid", "referral")[number(seed, "acquisition", i, 3)]


def products(seed, config):
    for i in range(1, PRODUCTS + 1):
        price, cost = catalog(seed, i)
        yield i, f"Produto {i:03}", ("casa", "esporte", "tecnologia", "livros")[i % 4], money(price), money(cost)


def orders(seed, config):
    for i in range(1, config["orders"] + 1):
        yield order(seed, i, config)[0]


def order_items(seed, config):
    for i in range(1, config["orders"] + 1):
        yield from items(seed, i)


def payments(seed, config):
    for i in range(1, config["orders"] + 1):
        record, minute = order(seed, i, config)
        total = sum(row[3] * row[4] - row[6] for row in items(seed, i))
        if i % 5 == 0:
            yield i * 10, i, timestamp(minute + 1), "failed", total
        if record[3] == "completed":
            first = (total / 2).quantize(money(1)) if i % 7 == 0 else total
            yield i * 10 + 1, i, timestamp(minute + 5), "captured", first
            if first != total:
                yield i * 10 + 2, i, timestamp(minute + 8), "captured", total - first


def refunds(seed, config):
    for i in range(1, config["orders"] + 1):
        record, minute = order(seed, i, config)
        if record[3] != "completed" or i % 11:
            continue
        total = sum(row[3] * row[4] - row[6] for row in items(seed, i))
        # Financial refunds do not return stock or reverse cost in this scenario.
        amount = (total * money(20)).quantize(money(1))
        yield i * 10 + 1, i, timestamp(minute + 15 * 1440), amount, "service_credit"
        if i % 22 == 0:
            yield i * 10 + 2, i, timestamp(minute + 20 * 1440), amount, "delivery_credit"


SCALES = {
    "small": {"customers": 300, "orders": 1200},
    "medium": {"customers": 3000, "orders": 30000},
    "large": {"customers": 12000, "orders": 300000},
}

TABLES = {
    "customers": (customers, "customer_id, registered_at, region, acquisition_channel"),
    "products": (products, "product_id, name, category, list_price, unit_cost"),
    "orders": (orders, "order_id, customer_id, ordered_at, status, channel, promised_at, delivered_at"),
    "order_items": (order_items, "order_id, line_no, product_id, quantity, unit_price, unit_cost, discount_amount"),
    "payments": (payments, "payment_id, order_id, attempted_at, status, amount"),
    "refunds": (refunds, "refund_id, order_id, refunded_at, amount, reason"),
}
