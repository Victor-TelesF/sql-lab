-- Conferência dos pontos de controle da trilha de Power BI (PB01–PB12).
-- Somente leitura. Cada linha traz o desafio, o item conferido, o valor
-- encontrado no banco, o valor esperado no enunciado e o resultado.
-- Uso: docker compose exec -T postgres psql -U lab -d sql_lab -f - < validation/powerbi.sql

\pset footer off

WITH checks(challenge, item, found, expected) AS (
    -- PB01 · CPI-U
    SELECT 'PB01', 'meses', (SELECT count(*) FROM bls_cpi.observations), 120
    UNION ALL
    SELECT 'PB01', 'variações em 12 meses',
           (SELECT count(*) FROM bls_cpi.observations a
              JOIN bls_cpi.observations b ON b.month = a.month - interval '12 months'), 108
    UNION ALL
    SELECT 'PB01', 'variações por ano civil',
           (SELECT count(*) FROM bls_cpi.observations a
              JOIN bls_cpi.observations b ON b.month = a.month - interval '12 months'
             WHERE extract(month FROM a.month) = 12), 9

    -- PB02 · World Development Indicators
    UNION ALL
    SELECT 'PB02', 'países', (SELECT count(DISTINCT country_code) FROM world_bank.observations), 6
    UNION ALL
    SELECT 'PB02', 'valores presentes',
           (SELECT count(value) FROM world_bank.observations WHERE year BETWEEN 2000 AND 2024), 450

    -- PB03 · MRTS
    UNION ALL
    SELECT 'PB03', 'séries',
           (SELECT count(DISTINCT category_code) FROM mrts_full.sales
             WHERE month BETWEEN date '2018-01-01' AND date '2024-12-01'
               AND category_code IN ('44000', '441', '444', '445', '447', '448', '452', '454')), 8
    UNION ALL
    SELECT 'PB03', 'valores',
           (SELECT count(sales_million_usd) FROM mrts_full.sales
             WHERE month BETWEEN date '2018-01-01' AND date '2024-12-01'
               AND category_code IN ('44000', '441', '444', '445', '447', '448', '452', '454')), 1344

    -- PB04 · NHTSA
    UNION ALL
    SELECT 'PB04', 'campanhas',
           (SELECT count(*) FROM nhtsa.campaigns
             WHERE received_on >= date '2024-01-01' AND received_on < date '2025-01-01'), 1073
    UNION ALL
    SELECT 'PB04', 'fabricantes',
           (SELECT count(DISTINCT manufacturer) FROM nhtsa.campaigns
             WHERE received_on >= date '2024-01-01' AND received_on < date '2025-01-01'), 262
    UNION ALL
    SELECT 'PB04', 'campanhas fora de 03/01–30/12/2024',
           (SELECT count(*) FROM nhtsa.campaigns
             WHERE received_on >= date '2024-01-01' AND received_on < date '2025-01-01'
               AND received_on NOT BETWEEN date '2024-01-03' AND date '2024-12-30'), 0

    -- PB05, PB06, PB08 · Comércio
    UNION ALL
    SELECT 'PB05', 'pedidos concluídos',
           (SELECT count(*) FROM commerce.orders WHERE status = 'completed'), 260634
    UNION ALL
    SELECT 'PB05', 'meses com pedidos concluídos',
           (SELECT count(DISTINCT date_trunc('month', ordered_at AT TIME ZONE 'UTC'))
              FROM commerce.orders WHERE status = 'completed'), 12
    UNION ALL
    SELECT 'PB05', 'canais', (SELECT count(DISTINCT channel) FROM commerce.orders), 3
    UNION ALL
    SELECT 'PB05', 'regiões', (SELECT count(DISTINCT region) FROM commerce.customers), 5
    UNION ALL
    SELECT 'PB05', 'categorias', (SELECT count(DISTINCT category) FROM commerce.products), 4
    UNION ALL
    SELECT 'PB08', 'clientes sem região', (SELECT count(*) FROM commerce.customers WHERE region IS NULL), 0

    -- PB07 · ComCat
    UNION ALL
    SELECT 'PB07', 'eventos',
           (SELECT count(*) FROM comcat_full.events
             WHERE origin_at >= timestamptz '2020-01-01 00:00Z' AND origin_at < timestamptz '2025-01-01 00:00Z'
               AND magnitude >= 4.5), 37273
    UNION ALL
    SELECT 'PB07', 'eventos acima de M8,2',
           (SELECT count(*) FROM comcat_full.events
             WHERE origin_at >= timestamptz '2020-01-01 00:00Z' AND origin_at < timestamptz '2025-01-01 00:00Z'
               AND magnitude > 8.2), 0

    -- PB09 · GHCN-Daily Brasil
    UNION ALL
    SELECT 'PB09', 'estações', (SELECT count(*) FROM ghcn_br.stations), 3219
    UNION ALL
    SELECT 'PB09', 'estações sem coordenadas',
           (SELECT count(*) FROM ghcn_br.stations WHERE latitude IS NULL OR longitude IS NULL), 0
    UNION ALL
    SELECT 'PB09', 'observações diárias', (SELECT count(*) FROM ghcn_br.observations), 8735509

    -- PB10 · EIA-930
    UNION ALL
    SELECT 'PB10', 'autoridades com balanço', (SELECT count(DISTINCT ba_code) FROM eia930.balance), 61
    UNION ALL
    SELECT 'PB10', 'autoridades fora de 8.784 horas',
           (SELECT count(*) FROM (SELECT ba_code FROM eia930.balance
                                   GROUP BY ba_code HAVING count(*) <> 8784) x), 0

    -- PB11, PB12 · NYC TLC
    UNION ALL
    SELECT 'PB11', 'corridas', (SELECT count(*) FROM tlc.yellow_trips), 41169720
    UNION ALL
    SELECT 'PB11', 'embarques fora de 2024',
           (SELECT count(*) FROM tlc.yellow_trips
             WHERE tpep_pickup_datetime <  timestamp '2024-01-01'
                OR tpep_pickup_datetime >= timestamp '2025-01-01'), 56
    UNION ALL
    SELECT 'PB11', 'zonas', (SELECT count(*) FROM tlc.taxi_zones), 265
    UNION ALL
    SELECT 'PB12', 'zonas de aeroporto',
           (SELECT count(*) FROM tlc.taxi_zones
             WHERE zone IN ('JFK Airport', 'LaGuardia Airport', 'Newark Airport')), 3
)
SELECT challenge AS desafio,
       item,
       found AS encontrado,
       expected AS esperado,
       CASE WHEN found = expected THEN 'ok' ELSE 'DIVERGE' END AS resultado
FROM checks
ORDER BY challenge, item;
