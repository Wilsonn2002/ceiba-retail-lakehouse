# Seguimiento del proyecto

Última actualización: 28 de noviembre de 2026.

## Progreso estimado

- Primer entregable: 32%.
- Proyecto completo: 22%.

Los porcentajes corresponden a una estimación interna del equipo.

## Primer entregable - 30 de noviembre

- [x] Análisis de requisitos.
- [x] Identificación de fuentes de datos.
- [x] Organización de archivos originales.
- [x] Instalación de herramientas.
- [x] Creación del repositorio GitHub.
- [x] Primer commit y push.
- [x] Configuración inicial de AWS.
- [x] Autenticación mediante AWS CLI.
- [x] Verificación de consultas a servicios AWS.
- [x] Creación del proyecto Neon ceiba-oltp.
- [ ] Restauración de la base transaccional.
- [ ] Validación de los conteos en PostgreSQL.
- [ ] Configuración de alertas de presupuesto.
- [ ] Infraestructura base con Terraform.
- [ ] Implementación de Landing.
- [ ] Implementación de Bronze.
- [ ] Prototipo del dashboard.
- [ ] Evidencias del primer entregable.

## Segundo entregable - 2 de diciembre

- [ ] Procesamiento de los lotes 01 y 02.
- [ ] Estandarización de los datos.
- [ ] Deduplicación en Silver.
- [ ] Validaciones mediante Athena.
- [ ] Modelo estrella en Gold.
- [ ] Primer endpoint de la API.

## Sustentación final - 9 de diciembre

- [ ] Segundo proyecto Neon ceiba-dw.
- [ ] Carga del modelo dimensional.
- [ ] API completa y documentada.
- [ ] Orquestación mediante Step Functions.
- [ ] Dashboard público.
- [ ] Procesamiento en vivo del lote 03.
- [ ] Validaciones finales.
- [ ] Evidencia de terraform destroy.

## Punto de continuación

Restaurar la base de datos original del profesor.

Archivo:

drive/base_inicial/retail_oltp.pgdump

Destino:

Neon / ceiba-oltp / neondb

Herramienta:

Docker con PostgreSQL y pg_restore compatible con el dump.

## Conteos esperados

| Tabla | Registros |
|---|---:|
| retail.factura | 648246 |
| retail.detalle_factura | 2360406 |
| retail.pago_factura | 673044 |
| retail.cliente | 120011 |

Estos conteos provienen del LEEME del profesor y todavía
deben verificarse después de la restauración.

## Pendientes importantes

- Confirmar la región us-east-2 con el docente.
- Verificar permisos de creación de recursos AWS.
- Configurar el acceso individual de ambos integrantes.
- Coordinar el estado compartido de Terraform.
- Mantener el lote 03 reservado para la sustentación.
- Respetar el presupuesto máximo de 20 USD.