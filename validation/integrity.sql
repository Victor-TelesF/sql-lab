-- Infrastructure validation only. No challenge answers or expected result tables.
BEGIN;
SET LOCAL statement_timeout = '120s';
CREATE FUNCTION pg_temp.assert_ok(ok boolean, message text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF ok IS DISTINCT FROM true THEN RAISE EXCEPTION '%', message; END IF;
END $$;
SELECT pg_temp.assert_ok((SELECT count(*) = 1 FROM lab.dataset), 'Manifesto ausente');
SELECT pg_temp.assert_ok(
    (SELECT count(*) FROM commerce.customers) = (SELECT (manifest #>> '{dimensions,customers}')::bigint FROM lab.dataset), 'Quantidade de clientes');
SELECT pg_temp.assert_ok(
    (SELECT count(*) FROM commerce.orders) = (SELECT (manifest #>> '{dimensions,orders}')::bigint FROM lab.dataset), 'Quantidade de pedidos');
SELECT pg_temp.assert_ok((SELECT count(*) = 60 FROM commerce.products), 'Catálogo incompleto');
SELECT pg_temp.assert_ok(
    NOT EXISTS (SELECT 1 FROM commerce.orders o LEFT JOIN commerce.order_items i USING(order_id) GROUP BY o.order_id HAVING count(i.line_no) NOT BETWEEN 1 AND 4), 'Pedido sem itens ou com itens demais');
SELECT pg_temp.assert_ok(
    NOT EXISTS (SELECT 1 FROM commerce.orders o JOIN commerce.customers c USING(customer_id) WHERE o.ordered_at < c.registered_at), 'Compra anterior ao cadastro');
SELECT pg_temp.assert_ok(
    (SELECT count(*) = 0 FROM commerce.orders o
        LEFT JOIN (SELECT order_id, sum(quantity * unit_price - discount_amount) total FROM commerce.order_items GROUP BY order_id) i USING(order_id)
        LEFT JOIN (SELECT order_id, sum(amount) total FROM commerce.payments WHERE status='captured' GROUP BY order_id) p USING(order_id)
        WHERE (o.status='completed' AND i.total IS DISTINCT FROM p.total)
           OR (o.status<>'completed' AND p.total IS NOT NULL)
    ), 'Conciliação dos pagamentos');
SELECT pg_temp.assert_ok(
    NOT EXISTS (SELECT 1 FROM commerce.refunds r JOIN commerce.orders o USING(order_id) WHERE o.status<>'completed' OR r.refunded_at<o.ordered_at), 'Estorno incompatível');
SELECT pg_temp.assert_ok(
    (SELECT count(*) = 0 FROM (SELECT order_id, sum(amount) total FROM commerce.refunds GROUP BY order_id) r
        JOIN (SELECT order_id, sum(amount) total FROM commerce.payments WHERE status='captured' GROUP BY order_id) p USING(order_id)
        WHERE r.total>p.total
    ), 'Estorno excede captura');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM commerce.payments WHERE status='failed'), 'Faltam tentativas falhas');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM commerce.payments WHERE status='captured' GROUP BY order_id HAVING count(*)>1), 'Faltam pagamentos fracionados');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM commerce.refunds GROUP BY order_id HAVING count(*)>1), 'Faltam estornos múltiplos');
SELECT pg_temp.assert_ok((SELECT count(DISTINCT customer_id) FROM commerce.orders) < (SELECT count(*) FROM commerce.customers), 'Faltam clientes inativos');
SELECT pg_temp.assert_ok((SELECT count(DISTINCT date_trunc('month', ordered_at)) = 12 FROM commerce.orders), 'Cobertura anual incompleta');
SELECT pg_temp.assert_ok(
    (SELECT count(*) FROM telemetry.sensors) = (SELECT (manifest #>> '{dimensions,sensors}')::bigint FROM lab.dataset), 'Quantidade de sensores');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw GROUP BY source_event_id HAVING count(*)>1), 'Faltam retransmissões');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE temperature_c IS NULL), 'Faltam temperaturas ausentes');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE temperature_c NOT BETWEEN -40 AND 85), 'Faltam temperaturas inválidas');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE battery_pct NOT BETWEEN 0 AND 100), 'Faltam baterias inválidas');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw r WHERE NOT EXISTS (SELECT 1 FROM telemetry.sensors s WHERE s.sensor_code=r.sensor_code)), 'Faltam sensores desconhecidos');
SELECT pg_temp.assert_ok(NOT EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE received_at<observed_at), 'Recepção anterior à observação');
ROLLBACK;
