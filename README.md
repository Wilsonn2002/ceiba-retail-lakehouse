# Ceiba Retail Lakehouse

## Descripción del proyecto

Proyecto final de Fundamentos de Computación Paralela y Distribuida
de la Universidad de Pamplona.

El proyecto consiste en desarrollar una arquitectura Lakehouse en AWS
para procesar, transformar y analizar los datos transaccionales de
Ceiba, una cadena ficticia de tiendas en Colombia.

## Objetivo

Construir una arquitectura de procesamiento distribuido que permita
integrar diferentes fuentes de datos, aplicar reglas de calidad,
generar un modelo dimensional y visualizar indicadores de ventas
mediante un tablero web público.

## Tecnologías

- Amazon Web Services (AWS)
- Amazon S3
- AWS Glue
- PySpark
- Amazon Athena
- AWS Lambda
- Amazon API Gateway
- AWS Step Functions
- Amazon DynamoDB
- AWS Secrets Manager
- PostgreSQL - Neon
- Terraform
- Docker
- Next.js
- Git y GitHub

## Arquitectura

Fuentes de datos -> Landing -> Bronze -> Silver -> Gold
-> Neon Data Warehouse -> API REST -> Dashboard

## Estructura del proyecto

| Carpeta | Descripción |
|---|---|
| drive | Datos originales de uso local, excluidos de Git |
| terraform | Infraestructura como código |
| glue | Procesamiento distribuido con PySpark |
| lambda | Funciones de ingesta y API |
| step-functions | Orquestación del procesamiento |
| sql | Consultas y modelo dimensional |
| frontend | Tablero web de indicadores |
| tests | Pruebas y validaciones |
| docs | Documentación técnica y evidencias |

## Cronograma

- Primer avance: 30 de noviembre de 2026.
- Segundo avance: 2 de diciembre de 2026.
- Sustentación final: 9 de diciembre de 2026.

## Seguridad

Los datos originales, las credenciales y los archivos sensibles
de configuración no se incluyen en el repositorio público.

## Presupuesto

El consumo de los servicios AWS no debe superar los 20 USD por grupo.

## Estado del proyecto

En desarrollo.

### Avances realizados

- [x] Análisis de los requisitos.
- [x] Identificación de las fuentes de datos.
- [x] Configuración del entorno de desarrollo.
- [x] Creación de la estructura inicial.
- [ ] Restauración de la base de datos en Neon.
- [ ] Despliegue de infraestructura con Terraform.
- [ ] Implementación de Landing y Bronze.
- [ ] Implementación de Silver y Gold.
- [ ] Desarrollo de la API.
- [ ] Orquestación con Step Functions.
- [ ] Desarrollo y publicación del dashboard.
- [ ] Pruebas finales y sustentación.

## Información académica

Universidad de Pamplona

Ingeniería de Sistemas

Fundamentos de Computación Paralela y Distribuida

Docente: Juan Alejandro Carrillo Jaimes

2026