# Seguimiento del proyecto

Última actualización: 30 de noviembre de 2026.

## Progreso estimado

- Primer entregable: 71%.
- Proyecto completo: 54%.

Los porcentajes corresponden a una estimación interna del equipo. El código de Landing, Bronze, Silver,
Gold, API y prototipo está construido y verificado **en local**; lo que sigue contando como pendiente es
todo lo que debe existir en AWS y Neon (ver `DECISIONES_TECNICAS.md`).

Verificado en local (sin AWS ni Neon): restauración del dump (conteos exactos), Landing, Bronze, Silver, Gold,
carga del DW, endpoint `/ventas/mensuales`, prototipo de tablero y `terraform validate`.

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
- [x] Restauración de la base transaccional en Neon (scripts listos y probados en PostgreSQL local; falta ejecutarlos contra ceiba-oltp).
- [x] Validación de los conteos en Neon (en local coinciden con el LEEME).
- [x] Configuración de alertas de presupuesto (creada con Terraform el 29-nov; cada destinatario debe confirmar la suscripción por correo).
- [ ] Infraestructura base con Terraform (aplicada parcialmente el 29-nov: estado remoto, 6 buckets, rol IAM, Athena, presupuesto y 3 bases de Glue; **faltan los 3 jobs y 3 crawlers de Glue, bloqueados por AWS**, ver DECISIONES_TECNICAS.md).
- [ ] Implementación de Landing (generada en local; falta subirla a S3).
- [ ] Implementación de Bronze (job probado en local; falta ejecutarlo en Glue).
- [x] Prototipo del dashboard (`frontend/prototipo`, datos agregados reales).
- [ ] Evidencias del primer entregable.

## Segundo entregable - 2 de diciembre

- [ ] Procesamiento de los lotes 01 y 02 (probado en local; falta Glue).
- [ ] Estandarización de los datos (reglas R1 a R6 con 8 pruebas unitarias; falta Glue).
- [ ] Deduplicación en Silver (1 154 duplicados eliminados en local; falta Glue).
- [ ] Validaciones mediante Athena.
- [ ] Modelo estrella en Gold (generado y conciliado en local; falta Glue).
- [ ] Primer endpoint de la API (`lambda/api`, probado contra un DW local; falta desplegar Lambda y API Gateway).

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
Verificar la infraestructura desplegada en AWS,
resolver el bloqueo de Glue y cargar la capa Landing
desde la base transaccional restaurada en Neon.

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