from .common import money, number, timestamp

PRODUCTS = 60


def catalog(seed, product_id):
    price = 1000 + number(seed, "price", product_id, 29001)
    cost = price * (35 + number(seed, "cost", product_id, 36)) // 100
    return price, cost


def order(seed, order_id, config):
    # A reserved inactive population supports investigation of absent activity.
    customer = 1 + number(seed, "customer", order_id, config["customers"] * 9 // 10)
    minute = number(seed, "ordered", order_id, 366 * 24 * 60)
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


TABLES = {"customers": customers, "products": products, "orders": orders, "order_items": order_items, "payments": payments, "refunds": refunds}
