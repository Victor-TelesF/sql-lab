-- Infrastructure validation only. No challenge answers or expected result tables.
BEGIN ISOLATION LEVEL REPEATABLE READ;
SET LOCAL statement_timeout = '120s';
SET LOCAL TIME ZONE 'UTC';
CREATE FUNCTION pg_temp.assert_ok(ok boolean, message text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    IF ok IS DISTINCT FROM true THEN RAISE EXCEPTION '%', message; END IF;
END $$;

-- Without a CLI selector, psql checks the complete catalog of domains.
\if :{?lab_domain}
\else
\set lab_domain all
\endif

SELECT :'lab_domain' IN ('all', 'commerce') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM lab.dataset WHERE domain = 'commerce'), 'Manifesto ausente: commerce');
SELECT pg_temp.assert_ok(
    (SELECT count(*) FROM commerce.customers) = (SELECT (manifest #>> '{dimensions,customers}')::bigint FROM lab.dataset WHERE domain = 'commerce'), 'Quantidade de clientes');
SELECT pg_temp.assert_ok(
    (SELECT count(*) FROM commerce.orders) = (SELECT (manifest #>> '{dimensions,orders}')::bigint FROM lab.dataset WHERE domain = 'commerce'), 'Quantidade de pedidos');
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
-- Earlier datasets keep their original validation until explicitly replaced.
SELECT (manifest->>'version')::int >= 3 AS commerce_demand FROM lab.dataset WHERE domain='commerce' \gset
\if :commerce_demand
WITH monthly AS (
    SELECT date_trunc('month', ordered_at)::date AS month, count(*) AS orders
    FROM commerce.orders GROUP BY 1
), expected AS (
    SELECT make_date(2024, m::int, 1) AS month, share
    FROM unnest(ARRAY[6,6,6,7,7,7,8,8,8,9,16,12]) WITH ORDINALITY AS weights(share,m)
)
SELECT pg_temp.assert_ok(bool_and(e.share IS NOT NULL AND a.orders IS NOT NULL
    AND a.orders * 100 = e.share * (SELECT sum(orders) FROM monthly)), 'Distribuição mensal da demanda')
FROM expected e FULL JOIN monthly a USING (month);

WITH history AS (
    SELECT c.customer_id, count(o.order_id) AS orders,
           count(o.order_id) FILTER (WHERE o.status='completed') AS purchases
    FROM commerce.customers c LEFT JOIN commerce.orders o USING(customer_id) GROUP BY c.customer_id
), bounds AS (
    SELECT (manifest#>>'{dimensions,orders}')::int / 1000 AS frequent,
           (manifest#>>'{dimensions,customers}')::int / 5 AS regular,
           (manifest#>>'{dimensions,customers}')::int * 89 / 100 AS buyers
    FROM lab.dataset WHERE domain='commerce'
)
SELECT pg_temp.assert_ok(count(*) FILTER (WHERE orders=0) >= count(*) / 10
    AND bool_or(orders>0 AND purchases=0) AND max(purchases)>50
    AND avg(purchases) FILTER (WHERE customer_id<=frequent) >
        avg(purchases) FILTER (WHERE customer_id BETWEEN frequent+1 AND frequent+regular)
    AND avg(purchases) FILTER (WHERE customer_id BETWEEN frequent+1 AND frequent+regular) >
        avg(purchases) FILTER (WHERE customer_id BETWEEN frequent+regular+1 AND buyers),
    'Perfis de frequência de compra')
FROM history CROSS JOIN bounds;

SELECT pg_temp.assert_ok(NOT EXISTS (
    SELECT FROM commerce.payments p JOIN commerce.orders o USING(order_id)
    WHERE p.attempted_at < o.ordered_at OR p.attempted_at >= '2025-02-01'
), 'Data de pagamento fora da janela');
SELECT pg_temp.assert_ok((SELECT max(refunded_at) >= '2025-01-01' AND max(refunded_at) < '2025-02-01'
    FROM commerce.refunds), 'Falta estorno na janela de caixa de janeiro de 2025');
\endif
\endif

SELECT :'lab_domain' IN ('all', 'telemetry') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM lab.dataset WHERE domain = 'telemetry'), 'Manifesto ausente: telemetry');
SELECT pg_temp.assert_ok(
    (SELECT count(*) FROM telemetry.sensors) = (SELECT (manifest #>> '{dimensions,sensors}')::bigint FROM lab.dataset WHERE domain = 'telemetry'), 'Quantidade de sensores');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw GROUP BY source_event_id HAVING count(*)>1), 'Faltam retransmissões');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE temperature_c IS NULL), 'Faltam temperaturas ausentes');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE temperature_c NOT BETWEEN -40 AND 85), 'Faltam temperaturas inválidas');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE battery_pct NOT BETWEEN 0 AND 100), 'Faltam baterias inválidas');
SELECT pg_temp.assert_ok(EXISTS (SELECT 1 FROM telemetry.readings_raw r WHERE NOT EXISTS (SELECT 1 FROM telemetry.sensors s WHERE s.sensor_code=r.sensor_code)), 'Faltam sensores desconhecidos');
SELECT pg_temp.assert_ok(NOT EXISTS (SELECT 1 FROM telemetry.readings_raw WHERE received_at<observed_at), 'Recepção anterior à observação');

SELECT (manifest->>'version')::int >= 3 AS telemetry_batches FROM lab.dataset WHERE domain='telemetry' \gset
\if :telemetry_batches
-- Compare each receipt to the expected grid, including planned absences and retries.
WITH dimensions AS (
    SELECT (manifest#>>'{dimensions,sensors}')::int AS sensors,
           (manifest#>>'{dimensions,slots}')::int AS slots
    FROM lab.dataset WHERE domain='telemetry'
), positions AS (
    SELECT event, (event-1)/sensors AS slot, (event-1)%sensors+1 AS sensor, slots
    FROM dimensions CROSS JOIN LATERAL generate_series(1::bigint, sensors::bigint * slots) AS event
), expected AS (
    SELECT 2*event+receipt AS ingestion_id,
           'evt-' || lpad(event::text, 9, '0') AS source_event_id,
           CASE WHEN event%83=0 THEN 'UNKNOWN' ELSE 'S' || lpad(sensor::text, 4, '0') END AS sensor_code,
           timestamptz '2024-01-01 00:00+00' + slot * interval '15 minutes' AS observed_at
    FROM positions CROSS JOIN (VALUES (0), (1)) receipts(receipt)
    WHERE event%41<>0
      AND NOT (sensor=1 AND slot<4 OR sensor=2 AND slot>=slots-4 OR sensor=3 AND slot BETWEEN 192 AND 215)
      AND (receipt=0 OR event%37=0 OR event%53=0 OR (sensor=4 AND slot=95))
)
SELECT pg_temp.assert_ok(count(*) = 0, 'Cobertura por sensor ou recepção fora do cenário esperado')
FROM expected e FULL JOIN telemetry.readings_raw r USING (ingestion_id)
WHERE e.ingestion_id IS NULL OR r.ingestion_id IS NULL
   OR (e.source_event_id, e.sensor_code, e.observed_at)
      IS DISTINCT FROM (r.source_event_id, r.sensor_code, r.observed_at);

SELECT pg_temp.assert_ok(count(*) = 0, 'Cadastro ou instalação de sensor incompatível')
FROM telemetry.sensors s
FULL JOIN (
    SELECT 'S' || lpad(sensor::text, 4, '0') AS sensor_code, 'Site-' || ((sensor-1)%4+1) AS site
    FROM lab.dataset CROSS JOIN LATERAL generate_series(1, (manifest#>>'{dimensions,sensors}')::int) AS sensor
    WHERE domain='telemetry'
) expected USING (sensor_code)
WHERE s.site IS DISTINCT FROM expected.site;

WITH expected AS (
    SELECT batch_id, timestamptz '2024-01-01 00:00+00' + (batch_id-1) * interval '24 hours' AS opened_at
    FROM lab.dataset CROSS JOIN LATERAL
        generate_series(1, (((manifest#>>'{dimensions,slots}')::int-1)*15+1083)/1440+1) AS batch_id
    WHERE domain='telemetry'
)
SELECT pg_temp.assert_ok(count(*) = 0, 'Janelas UTC dos lotes de ingestão')
FROM expected e FULL JOIN telemetry.ingestion_batches b USING (batch_id)
WHERE e.opened_at IS DISTINCT FROM b.opened_at
   OR b.closed_at IS DISTINCT FROM e.opened_at + interval '24 hours';

SELECT pg_temp.assert_ok(count(*) = 0, 'Recepção sem lote ou fora da janela do lote')
FROM telemetry.readings_raw r LEFT JOIN telemetry.ingestion_batches b USING (batch_id)
WHERE b.batch_id IS NULL OR r.received_at < b.opened_at OR r.received_at >= b.closed_at;

WITH primary_receipts AS (
    SELECT ingestion_id, ingestion_id/2 AS event, received_at-observed_at AS delay
    FROM telemetry.readings_raw WHERE ingestion_id%2=0
), timing AS (
    SELECT event, delay - CASE WHEN event%106=0 THEN interval '3 minutes' ELSE interval '0' END AS base_delay,
           (manifest#>>'{dimensions,sensors}')::int AS sensors
    FROM primary_receipts CROSS JOIN lab.dataset WHERE domain='telemetry'
)
SELECT pg_temp.assert_ok(count(*) = 0, 'Atrasos de transmissão fora do cenário')
FROM timing
WHERE CASE WHEN event=95*sensors+4 THEN base_delay <> interval '14 minutes'
           WHEN event%47=0 THEN base_delay NOT BETWEEN interval '6 hours' AND interval '18 hours'
           ELSE base_delay NOT BETWEEN interval '5 minutes'
               AND (25+20*(((event-1)%sensors)%4))*interval '1 minute' END;

SELECT pg_temp.assert_ok(count(*) = 0, 'Retransmissão ou desempate de conflito incompatível')
FROM telemetry.readings_raw extra JOIN telemetry.readings_raw first_id
  ON first_id.ingestion_id = extra.ingestion_id-1 AND extra.ingestion_id%2=1
WHERE extra.battery_pct IS DISTINCT FROM first_id.battery_pct
   OR CASE WHEN first_id.ingestion_id/2%53=0 THEN
          extra.temperature_c IS NOT DISTINCT FROM first_id.temperature_c
          OR extra.received_at-first_id.received_at IS DISTINCT FROM
              CASE WHEN first_id.ingestion_id/2%2=0 THEN interval '-3 minutes' ELSE interval '0' END
      ELSE extra.temperature_c IS DISTINCT FROM first_id.temperature_c
          OR extra.received_at-first_id.received_at <> interval '3 minutes' END;

SELECT pg_temp.assert_ok(count(*) = 0, 'Frequência de ausências ou valores fisicamente inválidos')
FROM telemetry.readings_raw
WHERE ingestion_id%2=0 AND (
       (temperature_c IS NULL) <> (ingestion_id/2%67=0)
    OR coalesce(temperature_c NOT BETWEEN -40 AND 85, false) <> (ingestion_id/2%59=0 AND ingestion_id/2%67<>0)
    OR (battery_pct IS NULL) <> (ingestion_id/2%73=0)
    OR coalesce(battery_pct NOT BETWEEN 0 AND 100, false) <> (ingestion_id/2%71=0 AND ingestion_id/2%73<>0)
);

WITH replayed AS (
    SELECT r.batch_id, count(*) AS receipts, min(p.reprocessed_at) AS first_replay
    FROM telemetry.reprocessed_receipts p JOIN telemetry.readings_raw r USING (ingestion_id)
    GROUP BY r.batch_id
), available AS (
    SELECT batch_id, count(*) AS receipts FROM telemetry.readings_raw GROUP BY batch_id
)
SELECT pg_temp.assert_ok(bool_or(p.batch_id=1) AND count(*) FILTER (
    WHERE p.receipts IS DISTINCT FROM a.receipts OR p.first_replay < b.closed_at
) = 0, 'Reprocessamento do lote ausente, parcial ou anterior ao fechamento')
FROM replayed p JOIN telemetry.ingestion_batches b USING (batch_id) LEFT JOIN available a USING (batch_id);
\endif
\endif

SELECT :'lab_domain' IN ('all', 'finance') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT FROM lab.dataset WHERE domain='finance'), 'Manifesto ausente: finance');
SELECT pg_temp.assert_ok(
    (SELECT count(*) FROM finance.portfolios) = (manifest #>> '{dimensions,portfolios}')::bigint
    AND (SELECT count(*) FROM finance.contracts) = (manifest #>> '{dimensions,contracts}')::bigint,
    'Quantidade de carteiras ou contratos')
FROM lab.dataset WHERE domain='finance';

WITH calendar AS (
    SELECT generate_series(timestamp '2024-01-01', timestamp '2026-12-01', interval '1 month')::date AS month
), published AS (
    SELECT *, lag(price_index) OVER (ORDER BY valid_from) AS prior_index
    FROM finance.economic_months
)
SELECT pg_temp.assert_ok(count(*) = 36 AND count(*) FILTER (
    WHERE c.month IS NULL OR p.valid_from IS NULL
       OR p.regime IS DISTINCT FROM CASE WHEN c.month < DATE '2024-07-01' THEN 'stable'
                                        WHEN c.month < DATE '2025-07-01' THEN 'pressure' ELSE 'easing' END
       OR p.annual_discount_rate IS DISTINCT FROM CASE p.regime WHEN 'stable' THEN 0.08
                                                                WHEN 'pressure' THEN 0.14 ELSE 0.09 END
       OR CASE
           WHEN c.month = DATE '2024-01-01' THEN p.monthly_inflation IS NOT NULL OR p.price_index <> 100
           ELSE p.price_index IS DISTINCT FROM round(p.prior_index * (1 + p.monthly_inflation), 8)
                OR NOT coalesce(CASE
                    WHEN c.month = DATE '2026-02-01' THEN p.monthly_inflation = -0.001
                    WHEN p.regime = 'stable' THEN p.monthly_inflation BETWEEN 0.002 AND 0.004
                    WHEN p.regime = 'pressure' THEN p.monthly_inflation BETWEEN 0.006 AND 0.008
                    ELSE p.monthly_inflation BETWEEN 0.001 AND 0.003 END, false)
          END
) = 0, 'Calendário, regimes ou encadeamento do índice econômico')
FROM calendar c FULL JOIN published p ON c.month=p.valid_from;

WITH mix AS (
    SELECT p.portfolio_id, p.mandate, count(c.contract_id) AS contracts,
           count(*) FILTER (WHERE c.kind = 'inflation_linked') AS indexed
    FROM finance.portfolios p LEFT JOIN finance.contracts c USING (portfolio_id)
    GROUP BY p.portfolio_id
)
SELECT pg_temp.assert_ok(count(*) FILTER (
    WHERE contracts <> (m.manifest #>> '{dimensions,contracts}')::bigint / (m.manifest #>> '{dimensions,portfolios}')::bigint
       OR indexed * 10 <> contracts * CASE mandate WHEN 'nominal' THEN 2 WHEN 'balanced' THEN 5 ELSE 8 END
) = 0 AND count(DISTINCT mandate) = 3, 'Composição das carteiras')
FROM mix CROSS JOIN lab.dataset m WHERE m.domain='finance';

WITH schedule AS (
    SELECT c.*, date_trunc('month', originated_on::timestamp) AS start_month,
           (date_trunc('month', originated_on::timestamp) + interval '1 month - 1 day')::date <> originated_on AS first_stub
    FROM finance.contracts c
)
SELECT pg_temp.assert_ok(count(*) FILTER (
    WHERE originated_on NOT BETWEEN DATE '2024-01-01' AND DATE '2025-12-31'
       OR (first_stub AND extract(day FROM originated_on) <> 15)
       OR date_trunc('month', matures_on::timestamp) <> start_month + make_interval(months => term_months)
       OR (extract(day FROM matures_on) <> 15
           AND matures_on <> (date_trunc('month', matures_on::timestamp) + interval '1 month - 1 day')::date)
       OR n.installments IS DISTINCT FROM term_months + first_stub::int
) = 0, 'Vigência do contrato ou quantidade de parcelas')
FROM schedule c
LEFT JOIN (SELECT contract_id, count(*) AS installments FROM finance.installments GROUP BY contract_id) n USING (contract_id);

WITH ledger AS (
    SELECT i.*, lag(paid_on) OVER contract_period AS previous_payment,
           coalesce(sum(base_amortization) OVER (
               PARTITION BY contract_id ORDER BY period_no ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
           ), 0) AS prior_amortization,
           row_number() OVER contract_period AS seq
    FROM finance.installments i
    WINDOW contract_period AS (PARTITION BY contract_id ORDER BY period_no)
), expected AS (
    SELECT l.*, c.original_principal, c.annual_coupon_rate,
           c.original_principal - l.prior_amortization AS opening_balance,
           coalesce(l.previous_payment, c.originated_on) AS expected_start,
           c.term_months + s.first_stub AS periods,
           CASE WHEN l.period_no = c.term_months + s.first_stub THEN c.matures_on ELSE
               (orig.valid_from + make_interval(months => l.period_no - s.first_stub + 1) - interval '1 day')::date END AS expected_payment,
           CASE c.kind WHEN 'fixed' THEN 1 ELSE paid.price_index END AS payment_index,
           CASE c.kind WHEN 'fixed' THEN 1 ELSE orig.price_index END AS origin_index
    FROM ledger l JOIN finance.contracts c USING (contract_id)
    LEFT JOIN finance.economic_months orig ON orig.valid_from = date_trunc('month', c.originated_on::timestamp)::date
    LEFT JOIN finance.economic_months paid ON paid.valid_from = date_trunc('month', l.paid_on::timestamp)::date
    CROSS JOIN LATERAL (SELECT (c.originated_on < orig.valid_until - 1)::int AS first_stub) s
)
SELECT pg_temp.assert_ok(count(*) FILTER (
    WHERE seq <> period_no OR accrued_from <> expected_start OR paid_on IS DISTINCT FROM expected_payment
       OR base_amortization IS DISTINCT FROM CASE WHEN period_no = periods THEN opening_balance ELSE trunc(original_principal / periods, 2) END
       OR closing_base_balance <> opening_balance - base_amortization
       OR (period_no = periods AND closing_base_balance <> 0)
       OR nominal_amortization IS DISTINCT FROM round(base_amortization * payment_index / origin_index, 2)
       OR nominal_interest IS DISTINCT FROM round(opening_balance *
           (power(1 + annual_coupon_rate, (paid_on - accrued_from)::numeric(36,30) / 365) - 1)
           * payment_index / origin_index, 2)
) = 0, 'Calendário, conciliação ou capitalização das parcelas')
FROM expected;
\endif

SELECT :'lab_domain' IN ('all', 'weather') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT FROM lab.dataset WHERE domain='weather'), 'Manifesto ausente: weather');

WITH settings AS (
    SELECT setting, count(*) AS stations,
           bool_and(latitude_deg BETWEEN -29 AND -22 AND longitude_deg BETWEEN -53 AND -47
               AND elevation_m BETWEEN CASE setting WHEN 'coast' THEN 0 WHEN 'interior' THEN 300
                                                  WHEN 'plateau' THEN 880 ELSE 1450 END
                                   AND CASE setting WHEN 'coast' THEN 150 WHEN 'interior' THEN 450
                                                  WHEN 'plateau' THEN 1030 ELSE 1600 END) AS locations_ok
    FROM weather.stations GROUP BY setting
)
SELECT pg_temp.assert_ok(
    (SELECT count(*)=4 AND bool_and(locations_ok AND stations*4=(m.manifest #>> '{dimensions,stations}')::int) FROM settings),
    'Estações meteorológicas ou localização')
FROM lab.dataset m WHERE domain='weather';

WITH slots AS (
    SELECT station_id,
           local_time::date - DATE '2023-01-01' AS day_no,
           extract(hour FROM local_time)::int AS hour_no,
           local_time::date AS local_day,
           quality
    FROM weather.observations
    CROSS JOIN LATERAL (SELECT observed_at AT TIME ZONE INTERVAL '-03:00' AS local_time) clock
), coverage AS (
    SELECT station_id, count(*) AS readings,
           bool_and(day_no BETWEEN 0 AND 1095 AND (hour_no<>0 OR day_no%41<>station_id%41)) AS positions_ok,
           bool_and(quality = CASE
               WHEN hour_no=8 AND day_no%37=station_id%37 THEN 'rain_missing'
               WHEN hour_no=2 AND (day_no%47=station_id%47 OR (station_id=2 AND local_day=DATE '2025-02-12'))
                   THEN 'temperature_error'
               ELSE 'ok'
           END) AS flags_ok
    FROM slots GROUP BY station_id
)
SELECT pg_temp.assert_ok(
           (manifest #>> '{dimensions,days}')::int=1096
           AND bool_and(coalesce(positions_ok AND readings=1096*12 - (1 + (1095 - station_id%41)/41), false)),
           'Calendário e cobertura das observações meteorológicas'),
       pg_temp.assert_ok(bool_and(coalesce(flags_ok, false)), 'Flags de qualidade meteorológica')
FROM weather.stations s LEFT JOIN coverage USING (station_id)
CROSS JOIN lab.dataset WHERE domain='weather'
GROUP BY manifest;

WITH by_hour AS (
    SELECT station_id, extract(year FROM local_time) AS local_year,
           extract(hour FROM local_time) AS local_hour, avg(temperature_c) AS temperature
    FROM weather.observations
    CROSS JOIN LATERAL (SELECT observed_at AT TIME ZONE INTERVAL '-03:00' AS local_time) clock
    WHERE quality<>'temperature_error'
    GROUP BY station_id, local_year, local_hour
), daily_cycle AS (
    SELECT station_id, local_year, count(*) AS hours,
           max(temperature) FILTER (WHERE local_hour=14) AS afternoon,
           min(temperature) FILTER (WHERE local_hour=6) AS dawn,
           max(temperature) FILTER (WHERE local_hour<>14) AS other_max,
           min(temperature) FILTER (WHERE local_hour<>6) AS other_min
    FROM by_hour GROUP BY station_id, local_year
)
SELECT pg_temp.assert_ok(bool_and(hours=12 AND afternoon>other_max AND dawn<other_min
                                AND afternoon-dawn BETWEEN 5 AND 12),
                        'Fase ou amplitude do ciclo diário meteorológico')
FROM daily_cycle;

WITH annual_signals AS (
    SELECT station_id, extract(year FROM local_time) AS local_year,
           count(DISTINCT extract(month FROM local_time)) AS months,
           avg(temperature_c) FILTER (WHERE extract(month FROM local_time) IN (1,2)) AS summer,
           avg(temperature_c) FILTER (WHERE extract(month FROM local_time) IN (6,7)) AS winter,
           corr(temperature_c, relative_humidity_pct) AS temperature_humidity,
           avg(relative_humidity_pct) FILTER (WHERE precipitation_mm>0) AS wet_humidity,
           avg(relative_humidity_pct) FILTER (WHERE precipitation_mm=0) AS dry_humidity
    FROM weather.observations
    CROSS JOIN LATERAL (SELECT observed_at AT TIME ZONE INTERVAL '-03:00' AS local_time) clock
    WHERE quality<>'temperature_error'
    GROUP BY station_id, local_year
)
SELECT pg_temp.assert_ok(bool_and(coalesce(months=12 AND summer-winter BETWEEN 4 AND 14, false)),
                        'Fase ou amplitude do ciclo anual meteorológico'),
       pg_temp.assert_ok(bool_and(coalesce(temperature_humidity < -0.5 AND wet_humidity-dry_humidity BETWEEN 8 AND 30, false)),
                        'Dependência entre temperatura, umidade e chuva')
FROM annual_signals;

WITH afternoons AS (
    SELECT station_id, local_time::date AS local_day, max(temperature_c) AS daily_high,
           max(precipitation_mm) AS rainfall
    FROM weather.observations
    CROSS JOIN LATERAL (SELECT observed_at AT TIME ZONE INTERVAL '-03:00' AS local_time) clock
    WHERE extract(month FROM local_time)=2 AND extract(day FROM local_time) BETWEEN 10 AND 16
      AND extract(hour FROM local_time) IN (12,14,16)
      AND quality<>'temperature_error'
    GROUP BY station_id, local_day
), contrast AS (
    SELECT station_id, count(*) AS days,
           avg(daily_high) FILTER (WHERE local_day>=DATE '2025-01-01') AS episode_high,
           avg(daily_high) FILTER (WHERE local_day<DATE '2025-01-01') AS reference_high,
           min(daily_high) FILTER (WHERE local_day>=DATE '2025-01-01') AS episode_min_high,
           max(rainfall) FILTER (WHERE local_day>=DATE '2025-01-01') AS episode_rain
    FROM afternoons GROUP BY station_id
)
SELECT pg_temp.assert_ok(bool_and(days=21 AND coalesce(CASE setting
    WHEN 'interior' THEN episode_high-reference_high BETWEEN 6 AND 13 AND episode_min_high>=37 AND episode_rain=0
    WHEN 'plateau' THEN episode_high-reference_high BETWEEN 5 AND 12 AND episode_min_high>=33 AND episode_rain=0
    ELSE abs(episode_high-reference_high)<=4
END, false)), 'Episódio quente válido e contraste regional')
FROM weather.stations LEFT JOIN contrast USING (station_id);
\endif

SELECT :'lab_domain' IN ('all', 'ocean') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT FROM lab.dataset WHERE domain='ocean'), 'Manifesto ausente: ocean');

WITH transects AS (
    SELECT transect, count(*) AS points, count(DISTINCT location) AS locations
    FROM ocean.points GROUP BY transect
)
SELECT pg_temp.assert_ok(count(*) = (SELECT (manifest #>> '{dimensions,transects}')::int
                                      FROM lab.dataset WHERE domain='ocean')
                         AND bool_and(points=3 AND locations=3), 'Pontos dos transectos de oceanografia')
FROM transects;

-- The primary keys and grid constraints make this count plus the endpoints
-- sufficient to detect missing samples, including an entirely missing series.
WITH coverage AS (
    SELECT point_id, 0 AS depth_m, count(*) AS samples, min(observed_at) AS first_at, max(observed_at) AS last_at
    FROM ocean.levels GROUP BY point_id
    UNION ALL
    SELECT point_id, depth_m, count(*), min(observed_at), max(observed_at)
    FROM ocean.currents GROUP BY point_id, depth_m
)
SELECT pg_temp.assert_ok(bool_and(c.samples IS NOT NULL AND c.samples=2880
    AND c.first_at=TIMESTAMPTZ '2024-01-01 00:00+00' AND c.last_at=TIMESTAMPTZ '2024-01-04 23:58+00'),
    'Grade de nível e corrente por ponto e profundidade')
FROM ocean.points CROSS JOIN (VALUES (0),(2),(8)) AS layers(depth_m)
LEFT JOIN coverage c USING (point_id, depth_m);

-- Compare the stored vector with the magnitude and bearing reconstructed
-- as components. This remains continuous on both sides of geographic north.
SELECT pg_temp.assert_ok(bool_and(
    abs(east_m_s - speed_m_s * sind(direction_deg)) <= 0.0002 AND
    abs(north_m_s - speed_m_s * cosd(direction_deg)) <= 0.0002
), 'Intensidade e rumo em relação aos componentes da corrente')
FROM ocean.currents;

WITH previous AS (
    SELECT level_m, lag(level_m, 360) OVER (PARTITION BY point_id ORDER BY observed_at) AS prior
    FROM ocean.levels
)
SELECT pg_temp.assert_ok(bool_and(level_m=prior), 'Periodicidade do nível em ciclos completos') FROM previous;

WITH previous AS (
    SELECT east_m_s, north_m_s,
           lag(east_m_s, 360) OVER w AS prior_east, lag(north_m_s, 360) OVER w AS prior_north
    FROM ocean.currents
    WINDOW w AS (PARTITION BY point_id, depth_m ORDER BY observed_at)
)
SELECT pg_temp.assert_ok(bool_and(east_m_s=prior_east AND north_m_s=prior_north),
                         'Periodicidade vetorial em ciclos completos') FROM previous;

-- On the first two complete cycles, a descending zero crossing at the mouth
-- fixes the common phase independently of seed and rounded high-water plateaus.
WITH crossings AS (
    SELECT p.transect, l.observed_at FROM ocean.points p JOIN ocean.levels l USING (point_id)
    JOIN ocean.levels later ON later.point_id=p.point_id AND later.observed_at=l.observed_at+interval '2 min'
    WHERE location='mouth' AND l.level_m=0 AND later.level_m<0
      AND l.observed_at < TIMESTAMPTZ '2024-01-02 00:00+00'
), probes AS (
    SELECT p.point_id, p.location, t.observed_at + CASE p.location WHEN 'mouth' THEN interval '0 min'
        WHEN 'channel' THEN interval '30 min' ELSE interval '70 min' END AS crossing
    FROM ocean.points p JOIN crossings t USING (transect)
)
SELECT pg_temp.assert_ok(count(*)=2*(SELECT count(*) FROM ocean.points) AND bool_and(
    z.level_m=0 AND lo.level_m BETWEEN -1.41 AND -0.73 AND hi.level_m=-lo.level_m
    AND shallow.direction_deg=90 AND deep.direction_deg=90
    AND abs(deep.speed_m_s-0.65*shallow.speed_m_s)<=0.0001
), 'Fase da maré, propagação no transecto e atraso em profundidade')
FROM probes p
JOIN ocean.levels z ON z.point_id=p.point_id AND z.observed_at=p.crossing
JOIN ocean.levels lo ON lo.point_id=p.point_id AND lo.observed_at=p.crossing+interval '3 hours'
JOIN ocean.levels hi ON hi.point_id=p.point_id AND hi.observed_at=p.crossing+interval '9 hours'
JOIN ocean.currents shallow ON shallow.point_id=p.point_id AND shallow.depth_m=2 AND shallow.observed_at=p.crossing
JOIN ocean.currents deep ON deep.point_id=p.point_id AND deep.depth_m=8 AND deep.observed_at=p.crossing+interval '10 min';

WITH turns AS (
    SELECT c.point_id, depth_m, direction_deg, lag(direction_deg) OVER
        (PARTITION BY c.point_id, depth_m ORDER BY observed_at) AS previous
    FROM ocean.currents c JOIN ocean.points p USING (point_id) WHERE location='mouth'
), pairs AS (
    SELECT point_id, depth_m, count(*) FILTER (WHERE previous=359 AND direction_deg=0) AS wraps
    FROM turns GROUP BY point_id, depth_m
)
SELECT pg_temp.assert_ok(bool_and(wraps BETWEEN 7 AND 8), 'Passagem de 359° para 0° na boca') FROM pairs;

-- After the ten-minute delay both deep components track the shallow
-- vector at 65% strength, including times away from the cardinal axes.
SELECT pg_temp.assert_ok(bool_and(abs(d.east_m_s-0.65*s.east_m_s)<=0.0001
                              AND abs(d.north_m_s-0.65*s.north_m_s)<=0.0001),
                         'Atenuação e atraso do perfil vertical da corrente')
FROM ocean.currents s JOIN ocean.currents d ON d.point_id=s.point_id
     AND d.observed_at=s.observed_at+interval '10 min'
WHERE s.depth_m=2 AND d.depth_m=8;
\endif

SELECT :'lab_domain' IN ('all','logistics') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT FROM lab.dataset WHERE domain='logistics'), 'Manifesto ausente: logistics');

SELECT pg_temp.assert_ok(count(*)=(SELECT (manifest #>> '{dimensions,networks}')::int
                                    FROM lab.dataset WHERE domain='logistics')
                         AND bool_and(nodes=4), 'Cobertura da rede logística')
FROM (SELECT network, count(*) AS nodes FROM logistics.nodes GROUP BY network) n;

WITH links AS (
    SELECT a.network, a.role AS src, b.role AS dst, a.network=b.network AS local_link
    FROM logistics.legs l JOIN logistics.nodes a ON a.node_id=l.origin_id
    JOIN logistics.nodes b ON b.node_id=l.destination_id
)
SELECT pg_temp.assert_ok(count(*)=(SELECT count(*) FROM logistics.nodes) AND bool_and(local_link AND
    (src,dst) IN (('origin','hub'),('hub','destination'),('origin','relay'),('relay','destination'))),
    'Traçados da rede logística') FROM links;

-- A shipment has one complete, conserved load/unload pair on each of two trips.
CREATE TEMP VIEW logistic_stages AS
SELECT e.shipment_id, e.stage, t.trip_id, l.origin_id, l.destination_id, t.departs_at, t.arrives_at,
       count(*) AS events, bool_and(e.pallets=s.pallets) AS balanced,
       bool_and(e.occurred_at=CASE e.kind WHEN 'load' THEN t.departs_at ELSE t.arrives_at END) AS timed
FROM logistics.events e JOIN logistics.trips t USING (trip_id)
JOIN logistics.legs l USING (leg_id) JOIN logistics.shipments s USING (shipment_id)
GROUP BY e.shipment_id, e.stage, t.trip_id, l.origin_id, l.destination_id;

SELECT pg_temp.assert_ok(count(*)=2*(SELECT count(*) FROM logistics.shipments)
                         AND bool_and(events=2 AND balanced), 'Conservação dos paletes por etapa')
FROM logistic_stages;

SELECT pg_temp.assert_ok(count(*)=(SELECT count(*) FROM logistics.shipments)
    AND bool_and(a.origin_id=s.origin_id AND a.destination_id=b.origin_id AND b.destination_id=s.destination_id),
    'Continuidade das rotas de expedição')
FROM logistics.shipments s JOIN logistic_stages a USING (shipment_id)
JOIN logistic_stages b USING (shipment_id) WHERE a.stage=1 AND b.stage=2;

SELECT pg_temp.assert_ok(bool_and(a.timed AND b.timed AND a.departs_at>=s.ready_at
    AND b.departs_at>=a.arrives_at+interval '20 min' AND b.arrives_at::date=s.ready_at::date),
    'Cronologia das expedições')
FROM logistics.shipments s JOIN logistic_stages a USING (shipment_id)
JOIN logistic_stages b USING (shipment_id) WHERE a.stage=1 AND b.stage=2;

WITH dispatch AS (
    SELECT b.departs_at, lag(b.departs_at) OVER (
        PARTITION BY b.origin_id,s.ready_at::date ORDER BY s.ready_at,s.shipment_id
    ) AS previous_dispatch
    FROM logistics.shipments s JOIN logistic_stages b USING (shipment_id) WHERE b.stage=2
)
SELECT pg_temp.assert_ok(NOT EXISTS (SELECT FROM dispatch WHERE departs_at<previous_dispatch),
                         'Ordem de liberação na transferência');

CREATE TEMP VIEW logistic_loads AS
SELECT t.*, n.network, n.role AS src, d.role AS dst, coalesce(used.pallets,0) AS used
FROM logistics.trips t JOIN logistics.legs l USING (leg_id)
JOIN logistics.nodes n ON n.node_id=l.origin_id JOIN logistics.nodes d ON d.node_id=l.destination_id
LEFT JOIN (SELECT trip_id, sum(pallets) AS pallets FROM logistics.events WHERE kind='load' GROUP BY trip_id) used
USING (trip_id);

SELECT pg_temp.assert_ok(bool_and(used<=capacity), 'Capacidade por partida') FROM logistic_loads;

WITH schedule AS (
    SELECT src,dst, departs_at::time AS departure, capacity,
           arrives_at-departs_at AS duration FROM logistic_loads
)
SELECT pg_temp.assert_ok(bool_and((src,dst,departure,capacity) IN (
    ('origin','hub','07:00'::time,24), ('hub','destination','09:00',12), ('hub','destination','14:00',12),
    ('origin','relay','07:30',12), ('relay','destination','10:30',12))
    AND duration BETWEEN interval '1 minute' * CASE WHEN dst='relay' THEN 70 WHEN src='relay' THEN 55 ELSE 60 END
                     AND interval '1 minute' * CASE WHEN dst='relay' THEN 80 WHEN src='relay' THEN 65 ELSE 70 END),
    'Horários e capacidades do serviço') FROM schedule;

WITH service_days AS (
    SELECT network, departs_at::date AS day, count(*) AS departures,
           max(used) FILTER (WHERE src='hub' AND departs_at::time='09:00') AS morning,
           max(used) FILTER (WHERE src='hub' AND departs_at::time='14:00') AS afternoon
    FROM logistic_loads GROUP BY network, departs_at::date
), demand AS (
    SELECT n.network, s.ready_at::date AS day, count(*) AS loads,
           count(*) FILTER (WHERE e.occurred_at>s.due_at) AS late
    FROM logistics.shipments s JOIN logistics.nodes n ON n.node_id=s.origin_id
    JOIN logistics.events e USING (shipment_id) WHERE e.stage=2 AND e.kind='unload'
    GROUP BY n.network, s.ready_at::date
)
SELECT pg_temp.assert_ok(count(*)=(SELECT count(*)*28 FROM logistics.nodes WHERE role='origin')
    AND bool_and(coalesce(s.departures=5 AND s.day BETWEEN DATE '2024-01-01' AND DATE '2024-01-28'
        AND CASE WHEN extract(isodow FROM s.day) IN (4,5)
        THEN d.loads=9 AND s.morning=12 AND s.afternoon=12 AND d.late=2
        ELSE d.loads=4 AND s.morning BETWEEN 8 AND 10 AND s.afternoon=0 AND d.late=0 END,false)),
    'Picos de demanda, filas e atrasos no hub')
FROM service_days s FULL JOIN demand d USING (network,day);
\endif

SELECT :'lab_domain' IN ('all','infra') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT FROM lab.dataset WHERE domain='infra'), 'Manifesto ausente: infra');

WITH inventory AS (
    SELECT h.host_id, h.zone, h.cpu_mcpu, h.memory_mib, count(a.allocation_id) AS replicas,
           sum(a.cpu_limit_mcpu) AS reserved_cpu, sum(a.memory_limit_mib) AS reserved_memory
    FROM infra.hosts h LEFT JOIN infra.allocations a USING (host_id) GROUP BY h.host_id
)
SELECT pg_temp.assert_ok(count(*)=(SELECT (manifest #>> '{dimensions,hosts}')::int
                                   FROM lab.dataset WHERE domain='infra')
    AND count(DISTINCT zone)=2 AND (SELECT array_agg(name ORDER BY name) FROM infra.services)=ARRAY['api','ledger']
    AND bool_and(replicas=2 AND reserved_cpu < cpu_mcpu AND reserved_memory < memory_mib),
    'Inventário e capacidade dos hosts')
FROM inventory;

-- A complete independent probe grid anchors both kinds of evidence.
SELECT pg_temp.assert_ok(count(*)=672*(SELECT count(*) FROM infra.allocations)
    AND bool_and(observed_at >= timestamptz '2024-01-01 00:00+00' AND observed_at < timestamptz '2024-01-08 00:00+00'
        AND mod(extract(epoch FROM observed_at),900)=0), 'Grade temporal das sondas')
FROM infra.probes;

SELECT pg_temp.assert_ok(count(*) FILTER (WHERE p.allocation_id IS NULL)=0 AND
    bool_and((s.allocation_id IS NULL) = (p.observed_at=timestamptz '2024-01-02 02:15+00')),
    'Cobertura e lacuna de coleta')
FROM infra.probes p FULL JOIN infra.samples s USING (allocation_id,observed_at);

WITH windows AS (
    SELECT a.allocation_id, v.name, i.kind, i.started_at, i.ended_at
    FROM infra.incidents i JOIN infra.allocations a USING (allocation_id) JOIN infra.services v USING (service_id)
)
SELECT pg_temp.assert_ok(count(*)=8*(SELECT count(*) FROM infra.hosts) AND bool_and(
    CASE WHEN name='api' THEN kind='saturation' AND started_at::date BETWEEN DATE '2024-01-01' AND DATE '2024-01-07'
         AND started_at::time=time '12:00' AND ended_at=started_at+interval '1 hour'
    ELSE kind='outage' AND started_at=timestamptz '2024-01-04 03:00+00'
         AND ended_at=started_at+interval '30 minutes' END), 'Cronologia dos incidentes')
FROM windows;

SELECT pg_temp.assert_ok(bool_and(p.available=(i.kind IS DISTINCT FROM 'outage') AND
    CASE WHEN s.allocation_id IS NULL THEN p.available
         WHEN i.kind='outage' THEN s.served_rps=0 AND s.cpu_mcpu=0 AND s.latency_ms IS NULL
         WHEN i.kind='saturation' THEN s.offered_rps>s.served_rps AND s.cpu_mcpu=a.cpu_limit_mcpu
              AND s.served_rps>0 AND s.latency_ms>=130
         ELSE s.served_rps=s.offered_rps AND s.cpu_mcpu<a.cpu_limit_mcpu AND s.latency_ms<50 END
    AND (s.allocation_id IS NULL OR (s.memory_mib<=a.memory_limit_mib AND s.cpu_mcpu=20*s.served_rps::bigint))), 'Sonda, serviço e recursos por intervalo')
FROM infra.probes p JOIN infra.allocations a USING (allocation_id)
LEFT JOIN infra.samples s USING (allocation_id,observed_at)
LEFT JOIN infra.incidents i ON i.allocation_id=p.allocation_id
    AND p.observed_at>=i.started_at AND p.observed_at<i.ended_at;

-- Compare each incident to the immediately preceding and following equal windows.
WITH phases AS (
    SELECT i.*, CASE WHEN s.observed_at<i.started_at THEN 'before'
                     WHEN s.observed_at<i.ended_at THEN 'during' ELSE 'after' END AS phase,
           s.offered_rps, s.cpu_mcpu, s.latency_ms, s.served_rps
    FROM infra.incidents i JOIN infra.samples s ON s.allocation_id=i.allocation_id
        AND s.observed_at >= i.started_at-(i.ended_at-i.started_at)
        AND s.observed_at < i.ended_at+(i.ended_at-i.started_at)
), reference AS (
    SELECT allocation_id, started_at, kind, count(*) AS slots,
           avg(offered_rps) FILTER (WHERE phase='during') AS demand,
           max(offered_rps) FILTER (WHERE phase<>'during') AS ref_demand,
           min(cpu_mcpu) FILTER (WHERE phase='during') AS cpu,
           max(cpu_mcpu) FILTER (WHERE phase<>'during') AS ref_cpu,
           min(latency_ms) FILTER (WHERE phase='during') AS latency,
           max(latency_ms) FILTER (WHERE phase<>'during') AS ref_latency,
           min(served_rps) FILTER (WHERE phase<>'during') AS ref_served
    FROM phases GROUP BY allocation_id, started_at, kind
)
SELECT pg_temp.assert_ok(bool_and(ref_served>0 AND CASE WHEN kind='outage' THEN slots=6
    ELSE slots=12 AND demand>2*ref_demand AND cpu>ref_cpu AND latency>3*ref_latency END),
    'Contraste dos incidentes com as janelas de referência')
FROM reference;
\endif

SELECT :'lab_domain' IN ('all','benchmark') AS check_domain \gset
\if :check_domain
SELECT pg_temp.assert_ok(EXISTS (SELECT FROM lab.dataset WHERE domain='benchmark'), 'Manifesto ausente: benchmark');

WITH config AS (
    SELECT (manifest #>> '{dimensions,events}')::bigint AS events,
           (manifest #>> '{dimensions,accounts}')::integer AS accounts,
           manifest->>'scale' AS scale, manifest->>'version' AS version
    FROM lab.dataset WHERE domain='benchmark'
)
SELECT pg_temp.assert_ok(version='1' AND accounts=204
    AND (SELECT count(*) FROM benchmark.accounts)=accounts
    AND events=CASE scale WHEN 'small' THEN 20000 WHEN 'medium' THEN 500000 WHEN 'large' THEN 4000000 END,
    'Perfil e cadastro de benchmark')
FROM config;

SELECT pg_temp.assert_ok(count(*)=(SELECT (manifest #>> '{dimensions,events}')::bigint
    FROM lab.dataset WHERE domain='benchmark') AND min(event_id)=1 AND max(event_id)=count(*)
    AND bool_and(observed_at=timestamptz '2024-01-01 00:00+00' + ((event_id-1)/100)*interval '1 minute'),
    'Contagem e grade de benchmark')
FROM benchmark.events;

WITH minutes AS (
    SELECT observed_at,
           count(*) FILTER (WHERE account_id=1) AS first_account,
           count(*) FILTER (WHERE account_id=2) AS second_account,
           count(*) FILTER (WHERE account_id=3) AS third_account,
           count(*) FILTER (WHERE failed) AS failures,
           count(*) FILTER (WHERE failed AND account_id=1) AS first_failures,
           count(*) FILTER (WHERE account_id=204) AS inactive
    FROM benchmark.events GROUP BY observed_at
)
SELECT pg_temp.assert_ok(bool_and(first_account=60 AND second_account=15 AND third_account=5
    AND failures=1 AND first_failures=1 AND inactive=0), 'Concentração e falhas de benchmark')
FROM minutes;

WITH tail AS (
    SELECT date_bin('10 minutes', observed_at, timestamptz '2024-01-01 00:00+00') AS window_start,
           account_id, count(*) AS event_count
    FROM benchmark.events WHERE account_id BETWEEN 4 AND 203
    GROUP BY window_start, account_id
)
SELECT pg_temp.assert_ok(count(*)=(SELECT (manifest #>> '{dimensions,events}')::bigint/5
    FROM lab.dataset WHERE domain='benchmark') AND bool_and(event_count=1), 'Cobertura das contas raras de benchmark')
FROM tail;
\endif

ROLLBACK;
