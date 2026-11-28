-- Data Warehouse (proyecto Neon ceiba-dw): modelo estrella de Gold.
-- Se carga con scripts/cargar_dw.py. NO se crea en el proyecto ceiba-oltp.

CREATE SCHEMA IF NOT EXISTS dw;
SET search_path = dw;

CREATE TABLE IF NOT EXISTS dim_fecha (
  fecha_key        integer PRIMARY KEY,           -- yyyymmdd
  fecha            date NOT NULL UNIQUE,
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

CREATE TABLE IF NOT EXISTS dim_tienda (
  cod_tienda          text PRIMARY KEY,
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

CREATE TABLE IF NOT EXISTS dim_producto (
  sku                 text PRIMARY KEY,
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
CREATE TABLE IF NOT EXISTS dim_cliente (
  cliente_key        bigint PRIMARY KEY,          -- hash del documento; 0 = consumidor final
  tipo_documento     text,
  numero_documento   text,
  nombre_cliente     text,
  es_empresa         boolean,
  genero             char(1),
  fecha_nacimiento   date,
  cod_municipio_dane char(5),
  municipio_valido   boolean,
  autoriza_datos     boolean
);

CREATE TABLE IF NOT EXISTS dim_canal (
  cod_canal   text PRIMARY KEY,
  nombre      text,
  es_digital  boolean
);

CREATE TABLE IF NOT EXISTS dim_medio_pago (
  cod_medio_pago text PRIMARY KEY,
  nombre         text,
  tipo           text
);

-- Grano: una fila por linea de factura no anulada
CREATE TABLE IF NOT EXISTS fact_ventas (
  cod_tienda      text    NOT NULL REFERENCES dim_tienda,
  prefijo         text    NOT NULL,
  numero          bigint  NOT NULL,
  linea           integer NOT NULL,
  fecha_key       integer NOT NULL REFERENCES dim_fecha,
  hora            integer,
  cod_canal       text REFERENCES dim_canal,
  cliente_key     bigint  NOT NULL REFERENCES dim_cliente,
  sku             text    NOT NULL REFERENCES dim_producto,
  cantidad        numeric(18,3),
  precio_unitario numeric(18,2),
  descuento_linea numeric(18,2),
  iva_linea       numeric(18,2),
  total_linea     numeric(18,2),
  es_contingencia boolean,
  fuente          text,
  PRIMARY KEY (cod_tienda, prefijo, numero, linea)
);
CREATE INDEX IF NOT EXISTS ix_fact_ventas_fecha ON fact_ventas (fecha_key, cod_tienda);

-- Grano: un pago de una factura no anulada
CREATE TABLE IF NOT EXISTS fact_pagos (
  cod_tienda     text    NOT NULL REFERENCES dim_tienda,
  prefijo        text    NOT NULL,
  numero         bigint  NOT NULL,
  secuencia      integer NOT NULL,
  fecha_key      integer NOT NULL REFERENCES dim_fecha,
  cod_medio_pago text REFERENCES dim_medio_pago,
  valor          numeric(18,2),
  franquicia     text,
  cuotas         integer,
  PRIMARY KEY (cod_tienda, prefijo, numero, secuencia)
);

-- Grano: meta mensual de una tienda
CREATE TABLE IF NOT EXISTS fact_meta_ventas (
  cod_tienda    text    NOT NULL,
  anio          integer NOT NULL,
  mes           integer NOT NULL,
  anio_mes_key  integer NOT NULL,
  meta_venta    numeric(18,2),
  PRIMARY KEY (cod_tienda, anio, mes)
);

-- Vista para el dashboard y la API: ventas mensuales por tienda frente a la meta (precios con IVA)
CREATE OR REPLACE VIEW v_ventas_mensuales AS
SELECT d.anio_mes, v.cod_tienda, t.nombre_tienda, t.nombre_departamento, t.region,
       sum(v.total_linea)            AS venta_total,
       count(DISTINCT (v.prefijo, v.numero)) AS facturas,
       m.meta_venta
FROM fact_ventas v
JOIN dim_fecha d  ON d.fecha_key = v.fecha_key
JOIN dim_tienda t ON t.cod_tienda = v.cod_tienda
LEFT JOIN fact_meta_ventas m
       ON m.cod_tienda = v.cod_tienda AND m.anio = d.anio AND m.mes = d.mes
GROUP BY d.anio_mes, v.cod_tienda, t.nombre_tienda, t.nombre_departamento, t.region, m.meta_venta;
