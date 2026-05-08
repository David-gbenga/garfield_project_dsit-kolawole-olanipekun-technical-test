# Athena workgroup and output bucket for Garfield

resource "aws_s3_bucket" "athena_output" {
  bucket = "${var.environment}-garfield-athena-output"

  tags = merge(var.tags, {
    Name = "${var.environment}-garfield-athena-output"
  })
}

resource "aws_s3_bucket_public_access_block" "athena_output" {
  bucket = aws_s3_bucket.athena_output.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "athena_output" {
  bucket = aws_s3_bucket.athena_output.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "athena_output" {
  bucket = aws_s3_bucket.athena_output.id

  rule {
    id     = "delete-old-results"
    status = "Enabled"

    expiration {
      days = var.query_result_retention_days
    }

    noncurrent_version_expiration {
      noncurrent_days = 7
    }
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "athena_output" {
  bucket = aws_s3_bucket.athena_output.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_athena_workgroup" "garfield" {
  name  = "${var.environment}-garfield"
  state = "ENABLED"

  configuration {
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${aws_s3_bucket.athena_output.bucket}/"

      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }

    engine_version {
      selected_engine_version = "Athena engine version 3"
    }
  }

  tags = var.tags
}
