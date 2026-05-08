output "workgroup_name" {
  description = "Athena workgroup name"
  value       = aws_athena_workgroup.garfield.name
}

output "workgroup_id" {
  description = "Athena workgroup ID"
  value       = aws_athena_workgroup.garfield.id
}

output "output_bucket_name" {
  description = "S3 bucket name for Athena output"
  value       = aws_s3_bucket.athena_output.bucket
}

output "output_bucket_arn" {
  description = "S3 bucket ARN for Athena output"
  value       = aws_s3_bucket.athena_output.arn
}
