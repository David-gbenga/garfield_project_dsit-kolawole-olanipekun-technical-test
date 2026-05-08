variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "eu-west-2"
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "preprod"
}

variable "image_tag" {
  description = "Docker image tag to deploy"
  type        = string
  default     = "latest"
}

variable "athena_database" {
  description = "Athena database name"
  type        = string
  default     = "analytics"
}

variable "data_bucket" {
  description = "S3 bucket containing source data"
  type        = string
  default     = "cats-preprod-raw-alpha"
}

variable "llm_provider" {
  description = "LLM provider (mock for dev, bedrock for prod)"
  type        = string
  default     = "bedrock"
}

variable "bedrock_model" {
  description = "Bedrock model ID"
  type        = string
  default     = "anthropic.claude-3-5-sonnet-20241022-v2:0"
}
