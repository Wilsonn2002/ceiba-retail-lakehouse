output "bucket_lakehouse" {
  description = "Nombre del unico bucket de datos"
  value       = aws_s3_bucket.lakehouse.id
}

output "rutas_s3" {
  description = "URI por prefijo de almacenamiento"
  value       = local.rutas_s3
}

# Compatibilidad con el script Fargate que agrega el esquema s3a://.
# Estos valores son bucket/prefijo, no nombres de buckets independientes.
output "buckets" {
  description = "Rutas bucket/prefijo sin esquema (compatibilidad)"
  value       = { for p in local.prefijos : p => "${aws_s3_bucket.lakehouse.id}/${p}" }
}

output "jobs_glue" {
  value = [for j in aws_glue_job.etl : j.name]
}

output "crawlers_glue" {
  value = [for c in aws_glue_crawler.zona : c.name]
}

output "workgroup_athena" {
  value = aws_athena_workgroup.ceiba.name
}
