# Evidencia de restauración de la base transaccional

Fecha: 30 de noviembre de 2026.

## Configuración

- Plataforma: Neon.
- Proyecto: ceiba-oltp.
- Base de datos: neondb.
- Motor: PostgreSQL 16.
- Región: AWS us-east-2 (Ohio).
- Esquema: retail.
- Herramienta: Docker y pg_restore.
- Conexión directa mediante SSL.

## Archivo restaurado

drive/base_inicial/retail_oltp.pgdump

## Procedimiento

Se ejecutó el script scripts/restaurar_neon.ps1
utilizando la imagen Docker postgres:16.

La restauración terminó correctamente.

Posteriormente se ejecutó scripts/verificar_neon.ps1
para comprobar los conteos de registros.

## Resultados

| Tabla | Obtenido | Esperado | Resultado |
|---|---:|---:|---|
| retail.factura | 648246 | 648246 | OK |
| retail.detalle_factura | 2360406 | 2360406 | OK |
| retail.pago_factura | 673044 | 673044 | OK |
| retail.cliente | 120011 | 120011 | OK |

- Total de registros de las cuatro tablas verificadas: 3801707.
- Tablas del esquema retail: 14.
- Tamaño de la base de datos: 623 MB.
- Validaciones de conteos exitosas: 4 de 4.

## Conclusión

La base transaccional fue restaurada exitosamente en Neon.
Los conteos de las cuatro tablas verificadas coinciden
exactamente con los valores esperados del LEEME del profesor.

La base queda disponible como fuente OLTP para la etapa
de ingesta del Lakehouse.

## Seguridad

Las credenciales de conexión no se almacenan en el
repositorio de GitHub.