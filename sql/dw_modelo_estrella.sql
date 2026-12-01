-- Data Warehouse (proyecto Neon ceiba-dw): modelo estrella de Gold.
-- Se carga con scripts/cargar_dw.py. NO se crea en el proyecto ceiba-oltp.
--
-- Grano declarado (una fila por...):
--   fact_ventas      linea de factura no anulada.
--   fact_pagos       pago de factura no anulada.
--   fact_meta_ventas tienda y mes.
--   agg_ventas_mes_tienda  mes y tienda.
--   agg_ventas_mes_canal   mes y canal.
--   agg_ventas_mes         mes.
--
-- Llaves sustitutas: bigint generadas en Gold con xxhash64 de la llave de negocio.
-- Cada dimension conserva su llave de negocio con restriccion UNIQUE (trazabilidad).
-- fecha_key es una llave sustituta inteligente con formato yyyymmdd.
--
-- El esquema se reconstruye completo en cada carga (idempotente): el loader ejecuta
-- este archivo dentro de una transaccion, de modo que un fallo no deja el DW a medias.

DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
SET search_path = dw;

-- ------------------------------------------------------------------ dimensiones
CREATE TABLE dim_fecha (
  fecha_key        integer PRIMARY KEY,           -- llave sustituta yyyymmdd
  fecha            date NOT NULL UNIQUE,          -- llave de negocio
  anio             integer NOT NULL,
  trimestre        integer NOT NULL,
  mes              integer NOT NULL,
  anio_mes         char(7) NOT NULL,
  dia              integer NOT NULL,
  dia_semana       integer NOT NULL,              -- 1 = domingo ... 7 = sabado
  es_fin_de_semana boolean NOT NULL,
  es_festivo       boolean NOT NULL,
  nombre_festivo   text
);

CREATE TABLE dim_tienda (
  tienda_key          bigint PRIMARY KEY,         -- llave sustituta
  cod_tienda          text NOT NULL UNIQUE,       -- llave de negocio
  nombre_tienda       text,
  formato             text,
  cod_zona            text,
  cod_municipio_dane  char(5),
  nombre_municipio    text,
  nombre_departamento text,
  region              text,
  latitud             numeric(10,6),
  longitud            numeric(10,6),
  area_venta_m2       numeric(12,2),
  estado              char(1),
  fecha_apertura      date,
  fecha_cierre        date
);

CREATE TABLE dim_producto (
  producto_key        bigint PRIMARY KEY,         -- llave sustituta
  sku                 text NOT NULL UNIQUE,       -- llave de negocio
  ean13               char(13),
  descripcion         text,
  cod_categoria       text,
  categoria           text,
  cod_categoria_padre text,
  cod_marca           text,
  marca               text,
  es_marca_propia     boolean,
  unidad_medida       text,
  contenido           numeric(12,3),
  es_granel           boolean,
  tarifa_iva          numeric(5,2),
  activo              boolean
);

-- Sin email ni celular: el DW no necesita datos de contacto (minimizacion de datos personales)
CREATE TABLE dim_cliente (
  cliente_key        bigint PRIMARY KEY,          -- llave sustituta (hash del documento; 0 = consumidor final)
  tipo_documento     text,
  numero_documento   text,
  nombre_cliente     text,
  es_empresa         boolean,
  genero             char(1),
  fecha_nacimiento   date,
  cod_municipio_dane char(5),
  municipio_valido   boolean,
  autoriza_datos     boolean,
  UNIQUE (tipo_documento, numero_documento)
);

CREATE TABLE dim_canal (
  canal_key  bigint PRIMARY KEY,                  -- llave sustituta
  cod_canal  text NOT NULL UNIQUE,                -- llave de negocio
  nombre     text,
  es_digital boolean
);

CREATE TABLE dim_medio_pago (
  medio_pago_key bigint PRIMARY KEY,              -- llave sustituta
  cod_medio_pago text NOT NULL UNIQUE,            -- llave de negocio
  nombre         text,
  tipo           text
);

-- ------------------------------------------------------------------ hechos
-- Grano: una fila por linea de factura no anulada
CREATE TABLE fact_ventas (
  tienda_key      bigint  NOT NULL REFERENCES dim_tienda,
  prefijo         text    NOT NULL,               -- dimension degenerada (factura)
  numero          bigint  NOT NULL,               -- dimension degenerada (factura)
  linea           integer NOT NULL,
  fecha_key       integer NOT NULL REFERENCES dim_fecha,
  hora            integer,                        -- dimension degenerada (hora local)
  canal_key       bigint  REFERENCES dim_canal,
  cliente_key     bigint  NOT NULL REFERENCES dim_cliente,
  producto_key    bigint  NOT NULL REFERENCES dim_producto,
  cantidad        numeric(18,3),
  precio_unitario numeric(18,2),
  descuento_linea numeric(18,2),
  iva_linea       numeric(18,2),
  total_linea     numeric(18,2),
  es_contingencia boolean,
  fuente          text,
  PRIMARY KEY (tienda_key, prefijo, numero, linea)
);
CREATE INDEX ix_fact_ventas_fecha    ON fact_ventas (fecha_key, tienda_key);
CREATE INDEX ix_fact_ventas_producto ON fact_ventas (producto_key);

-- Grano: un pago de una factura no anulada
CREATE TABLE fact_pagos (
  tienda_key     bigint  NOT NULL REFERENCES dim_tienda,
  prefijo        text    NOT NULL,
  numero         bigint  NOT NULL,
  secuencia      integer NOT NULL,
  fecha_key      integer NOT NULL REFERENCES dim_fecha,
  medio_pago_key bigint  REFERENCES dim_medio_pago,
  valor          numeric(18,2),
  franquicia     text,
  cuotas         integer,
  PRIMARY KEY (tienda_key, prefijo, numero, secuencia)
);

-- Grano: meta mensual de una tienda
CREATE TABLE fact_meta_ventas (
  tienda_key   bigint  NOT NULL REFERENCES dim_tienda,
  anio         integer NOT NULL,
  mes          integer NOT NULL,
  anio_mes_key integer NOT NULL,
  meta_venta   numeric(18,2),
  PRIMARY KEY (tienda_key, anio, mes)
);

-- ------------------------------------------------------------------ agregados
-- Agregado: una fila por mes y tienda (base del dashboard y de /ventas/mensuales)
CREATE TABLE agg_ventas_mes_tienda (
  anio_mes         char(7) NOT NULL,
  tienda_key       bigint  NOT NULL REFERENCES dim_tienda,
  venta_total      numeric(18,2) NOT NULL,
  facturas         bigint  NOT NULL,
  lineas           bigint  NOT NULL,
  unidades         numeric(18,3) NOT NULL,
  meta_venta       numeric(18,2),
  cumplimiento_pct numeric(6,1),
  PRIMARY KEY (anio_mes, tienda_key)
);

-- Agregado: una fila por mes y canal
CREATE TABLE agg_ventas_mes_canal (
  anio_mes    char(7) NOT NULL,
  canal_key   bigint  NOT NULL REFERENCES dim_canal,
  venta_total numeric(18,2) NOT NULL,
  facturas    bigint  NOT NULL,
  lineas      bigint  NOT NULL,
  PRIMARY KEY (anio_mes, canal_key)
);

-- Agregado: una fila por mes (tarjeta de resumen del dashboard)
CREATE TABLE agg_ventas_mes (
  anio_mes        char(7) PRIMARY KEY,
  venta_total     numeric(18,2) NOT NULL,
  facturas        bigint  NOT NULL,
  lineas          bigint  NOT NULL,
  unidades        numeric(18,3) NOT NULL,
  tiendas_activas integer NOT NULL
);

-- ------------------------------------------------------------------ vista de consumo
-- Vista para el dashboard y la API: ventas mensuales por tienda frente a la meta
-- (precios con IVA). Resuelve las llaves sustitutas y expone la llave de negocio.
CREATE OR REPLACE VIEW v_ventas_mensuales AS
SELECT d.anio_mes, t.cod_tienda, t.nombre_tienda, t.nombre_departamento, t.region,
       sum(v.total_linea)            AS venta_total,
       count(DISTINCT (v.prefijo, v.numero)) AS facturas,
       m.meta_venta
FROM fact_ventas v
JOIN dim_fecha d  ON d.fecha_key = v.fecha_key
JOIN dim_tienda t ON t.tienda_key = v.tienda_key
LEFT JOIN fact_meta_ventas m
       ON m.tienda_key = v.tienda_key AND m.anio = d.anio AND m.mes = d.mes
GROUP BY d.anio_mes, t.cod_tienda, t.nombre_tienda, t.nombre_departamento, t.region, m.meta_venta;
