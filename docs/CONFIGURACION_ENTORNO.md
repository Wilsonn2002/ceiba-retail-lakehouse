# Configuración del entorno de desarrollo

## Ceiba Retail Lakehouse

Fecha de actualización: 28 de noviembre de 2026.

## 1. Herramientas de desarrollo

Herramientas instaladas y verificadas en el equipo inicial:

| Herramienta | Versión |
|---|---|
| Visual Studio Code | Instalado |
| Git | 2.56.1 |
| GitHub Desktop | Instalado |
| Docker | 29.9.3 |
| Docker Compose | 5.7.1 |
| WSL | 2.7.14.0 |
| Python | 3.14.5 |
| Node.js | 26.13.1 |
| npm | 11.20.0 |
| Terraform | 1.17.2 |
| AWS CLI | 2.42.5 |

Para el procesamiento PySpark se utilizará un entorno compatible
con la versión seleccionada de AWS Glue.

### Segundo equipo (Duvan Bonilla)

Verificado el 28 de noviembre de 2026 tras instalar con winget:

| Herramienta | Versión |
|---|---|
| Git | 2.54.0 |
| Docker | 29.9.3 (motor verificado con hello-world) |
| AWS CLI | 2.42.5 |
| Terraform | 1.17.2 |
| GitHub CLI | 2.106.0 |

Acceso al repositorio verificado con la cuenta BonillaDuvan
(permiso WRITE).

## 2. Repositorio GitHub

Repositorio público:

https://github.com/Wilsonn2002/ceiba-retail-lakehouse

Rama principal: main.

Los datos originales y las credenciales están excluidos mediante
el archivo .gitignore.

## 3. Configuración de AWS

- Proyecto: Ceiba Retail Lakehouse.
- Plan: gratuito.
- Créditos iniciales: 100 USD.
- Presupuesto máximo académico: 20 USD.
- Región operativa: us-east-2 (Ohio).
- Perfil AWS CLI: ceiba.
- Autenticación: credenciales temporales mediante aws login.

### Autenticación desde otro equipo

    aws login --profile ceiba --region us-east-2
    aws configure set region us-east-2 --profile ceiba
    aws sts get-caller-identity --profile ceiba

Cada integrante debe utilizar sus propias credenciales y tener
acceso autorizado al mismo proyecto.

## 4. Justificación del cambio de región

La arquitectura original propone us-east-1 (Norte de Virginia).

Durante las pruebas de conexión, AWS devolvió AccessDeniedException
debido a una denegación explícita mediante una política SCP.

Se realizaron las mismas consultas en us-east-2 (Ohio), obteniendo
resultados exitosos.

Por este motivo se seleccionó provisionalmente us-east-2 para
el desarrollo del proyecto.

El cambio queda pendiente de aprobación del docente.

## 5. Servicios AWS verificados

Se comprobaron operaciones de consulta en:

- Amazon S3.
- AWS Glue Data Catalog.
- AWS Glue ETL Jobs.
- AWS Glue Crawlers.
- Amazon Athena.
- AWS Lambda.
- Amazon API Gateway.
- AWS Step Functions.
- Amazon DynamoDB.
- AWS Secrets Manager.
- IAM.
- Amazon CloudWatch.

La consulta de AWS Budgets terminó con código de salida 0,
aunque no devolvió resultados visibles.

Los permisos de creación de recursos todavía deben verificarse.

## 6. Configuración de Neon

- Organización: Ceiba Retail Lakehouse.
- Proyecto OLTP: ceiba-oltp.
- Motor: PostgreSQL 16.
- Base de datos: neondb.
- Región: AWS us-east-2 (Ohio).
- Plan: gratuito.
- Almacenamiento anunciado: 1 GB.

La base transaccional todavía no ha sido restaurada.

Posteriormente se creará un segundo proyecto llamado ceiba-dw
para almacenar el modelo dimensional.

## 7. Seguridad

- No publicar credenciales en GitHub.
- No compartir contraseñas personales.
- Utilizar conexiones PostgreSQL mediante TLS.
- Mantener los datos originales fuera del repositorio.
- No publicar archivos tfstate.
- Configurar permisos IAM por servicio.
- Coordinar el estado de Terraform entre los integrantes.

## 8. Control de costos

Presupuesto máximo establecido por el docente: 20 USD.

Pendiente configurar alertas de presupuesto a 10 y 20 USD
mediante Terraform.

No se han desplegado recursos de procesamiento hasta el momento.

## 9. Estado actual

La configuración inicial del entorno está prácticamente terminada.

El siguiente paso es restaurar la base transaccional en Neon
mediante Docker y pg_restore.