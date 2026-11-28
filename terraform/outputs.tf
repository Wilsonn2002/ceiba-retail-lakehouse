output "buckets" {
  description = "Buckets del data lake por zona"
  value       = { for k, b in aws_s3_bucket.zona : k => b.id }
}

output "jobs_glue" {
  value = [for j in aws_glue_job.etl : j.name]
}

output "workgroup_athena" {
  value = aws_athena_workgroup.ceiba.name
}
