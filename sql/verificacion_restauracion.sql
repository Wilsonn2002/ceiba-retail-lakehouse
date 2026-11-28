-- Verificacion de la restauracion de retail_oltp.pgdump en Neon (ceiba-oltp).
-- Conteos esperados segun el LEEME del profesor.

SELECT t.tabla, t.filas, t.esperado,
       CASE WHEN t.filas = t.esperado THEN 'OK' ELSE 'REVISAR' END AS resultado
FROM (
  SELECT 'retail.factura'         AS tabla, (SELECT count(*) FROM retail.factura)         AS filas,  648246 AS esperado
  UNION ALL
  SELECT 'retail.detalle_factura',          (SELECT count(*) FROM retail.detalle_factura),           2360406
  UNION ALL
  SELECT 'retail.pago_factura',             (SELECT count(*) FROM retail.pago_factura),               673044
  UNION ALL
  SELECT 'retail.cliente',                  (SELECT count(*) FROM retail.cliente),                    120011
) t;

-- Debe devolver 14 tablas en el esquema retail
SELECT count(*) AS tablas_en_retail
FROM information_schema.tables
WHERE table_schema = 'retail' AND table_type = 'BASE TABLE';

-- Tamano de la base (debe quedar cerca de 700 MB, limite del plan gratuito: 1 GB)
SELECT pg_size_pretty(pg_database_size(current_database())) AS tamano_base;
