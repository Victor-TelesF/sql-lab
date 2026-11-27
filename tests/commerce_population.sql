-- Prerequisites for the commerce acceptance datasets.
-- Return the IDs of any unsupported investigations. No student result sets.
WITH completed AS (
    SELECT o.order_id, o.customer_id, o.ordered_at, o.channel, c.region, c.acquisition_channel,
           o.delivered_at, o.delivered_at > o.promised_at AS late
    FROM commerce.orders o JOIN commerce.customers c USING(customer_id) WHERE o.status='completed'
), buyers AS (
    SELECT customer_id, acquisition_channel, min(ordered_at) AS first_at, max(ordered_at) AS last_at,
           count(*) AS purchases FROM completed GROUP BY customer_id, acquisition_channel
), repeat_windows AS (
    SELECT b.acquisition_channel, b.first_at,
        bool_or(c.ordered_at>b.first_at AND c.ordered_at<=b.first_at+interval '30 days') AS returned_30,
        bool_or(c.ordered_at>b.first_at AND c.ordered_at<=b.first_at+interval '90 days') AS returned_90
    FROM buyers b JOIN completed c USING (customer_id)
    GROUP BY b.customer_id, b.acquisition_channel, b.first_at
), channels AS (
    SELECT channel, count(*) AS n, count(DISTINCT ordered_at::date) AS days,
           bool_or(late) AND bool_or(NOT late) AS mixed FROM completed
    WHERE delivered_at<'2025-01-01' GROUP BY channel
), transitions AS (
    SELECT customer_id, (array_agg(channel ORDER BY ordered_at DESC,order_id DESC)
        FILTER (WHERE ordered_at<'2024-07-01'))[1] AS outgoing,
        (array_agg(channel ORDER BY ordered_at,order_id)
        FILTER (WHERE ordered_at>='2024-07-01'))[1] AS incoming
    FROM completed GROUP BY customer_id
), tickets AS (
    SELECT c.order_id, c.customer_id, c.channel, sum(i.quantity*i.unit_price-i.discount_amount) AS sale
    FROM completed c JOIN commerce.order_items i USING(order_id) GROUP BY c.order_id,c.customer_id,c.channel
), net AS (
    SELECT t.*, sale-coalesce(r.amount,0) AS revenue FROM tickets t
    LEFT JOIN (SELECT order_id,sum(amount) AS amount FROM commerce.refunds GROUP BY order_id) r USING(order_id)
), months AS (
    SELECT date_trunc('month',ordered_at) AS month,count(*) AS n FROM commerce.orders GROUP BY 1
), checks(id,ok) AS (VALUES
    ('C01', (SELECT count(DISTINCT (region,acquisition_channel))=15 FROM commerce.customers)),
    ('C02/C05', (SELECT count(DISTINCT (date_trunc('month',ordered_at),channel))=36 FROM completed)),
    ('C03', EXISTS (SELECT FROM commerce.customers c WHERE NOT EXISTS (SELECT FROM commerce.orders o WHERE o.customer_id=c.customer_id))
        AND EXISTS (SELECT FROM commerce.orders GROUP BY customer_id HAVING bool_and(status<>'completed'))),
    ('C04', (SELECT count(*)=5 AND bool_and(mixed) FROM
        (SELECT bool_or(late) AND bool_or(NOT late) AS mixed FROM completed GROUP BY region) regions)),
    ('C06', EXISTS (SELECT FROM commerce.payments GROUP BY order_id HAVING count(*) FILTER (WHERE status='captured')>1)
        AND EXISTS (SELECT FROM commerce.refunds GROUP BY order_id HAVING count(*)>1)),
    ('C07', (SELECT count(*)=3 AND bool_and(mixed) FROM (SELECT bool_or(returned_30) AND bool_or(NOT returned_30) AS mixed
        FROM repeat_windows WHERE first_at<'2024-12-02' GROUP BY acquisition_channel) groups_30)),
    ('C08', (SELECT count(DISTINCT date_trunc('month',first_at))>=6 AND
        bool_or(date_trunc('month',last_at)>date_trunc('month',first_at)) FROM buyers)),
    ('C09/C20', (SELECT count(*)>=100 AND min(amount)>0 AND max(amount)>min(amount)
        FROM (SELECT sum(revenue) AS amount FROM net GROUP BY customer_id) amounts)),
    ('C10/C23', EXISTS (SELECT FROM commerce.refunds r JOIN completed c USING(order_id)
        WHERE c.ordered_at>='2024-12-01' AND r.refunded_at>='2025-01-01')
        AND EXISTS (SELECT FROM commerce.refunds r JOIN completed c USING(order_id)
        WHERE c.ordered_at<'2024-12-01' AND r.refunded_at<'2025-01-01')),
    ('C11', (SELECT count(*)=3 AND bool_and(different>1) FROM
        (SELECT count(DISTINCT sale) AS different FROM tickets GROUP BY channel) values_by_channel)),
    ('C12/C19', (SELECT count(DISTINCT purchases)>=3 AND count(*)>=10 FROM buyers WHERE purchases>=2)),
    ('C13', (SELECT count(*)=3 AND bool_and(mixed AND days>1) FROM channels)),
    ('C15', (SELECT bool_or(outgoing=incoming) AND bool_or(outgoing<>incoming) FROM transitions)),
    ('C16', (SELECT bool_or(o.status='completed') AND bool_or(o.status<>'completed') FROM commerce.orders o
        JOIN commerce.payments p USING(order_id) WHERE p.status='failed')),
    ('C17', (SELECT count(*)=5 AND min(categories)>=2 FROM (SELECT count(DISTINCT p.category) AS categories
        FROM completed c JOIN commerce.order_items i USING(order_id) JOIN commerce.products p USING(product_id) GROUP BY c.region) by_region)),
    ('C18/C21', (SELECT count(*)=12 AND min(n)>0 FROM months)),
    ('C22', (SELECT count(*)=3 AND bool_and(mixed) FROM (SELECT bool_or(returned_90) AND bool_or(NOT returned_90) AS mixed
        FROM repeat_windows WHERE first_at<'2024-07-01' GROUP BY acquisition_channel) groups_90))
)
SELECT id FROM checks WHERE ok IS DISTINCT FROM true ORDER BY id;
