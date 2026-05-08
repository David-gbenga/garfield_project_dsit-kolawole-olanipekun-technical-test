terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  backend "s3" {
    bucket         = "garfield-terraform-state"
    key            = "preprod/terraform.tfstate"
    region         = "eu-west-2"
    encrypt        = true
    dynamodb_table = "garfield-terraform-locks"
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Environment = "preprod"
      Project     = "Garfield"
      ManagedBy   = "Terraform"
    }
  }
}

# Data sources to read existing CATS infrastructure
data "aws_vpc" "cats" {
  filter {
    name   = "tag:Name"
    values = ["cats-preprod-vpc"]
  }
}

data "aws_subnets" "private" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.cats.id]
  }

  filter {
    name   = "tag:Type"
    values = ["private"]
  }
}

data "aws_subnets" "public" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.cats.id]
  }

  filter {
    name   = "tag:Type"
    values = ["public"]
  }
}

data "aws_caller_identity" "current" {}

# ACM certificate (must be created manually or via separate Terraform)
data "aws_acm_certificate" "garfield" {
  domain   = "garfield.preprod.cats.dsit.gov.uk"
  statuses = ["ISSUED"]
}

# Networking module
module "networking" {
  source = "../../modules/networking"

  environment = var.environment
  vpc_id      = data.aws_vpc.cats.id

  tags = local.common_tags
}

# IAM module
module "iam" {
  source = "../../modules/iam"

  environment           = var.environment
  aws_region            = var.aws_region
  aws_account_id        = data.aws_caller_identity.current.account_id
  athena_workgroup      = module.athena.workgroup_name
  athena_output_bucket  = module.athena.output_bucket_name
  data_bucket           = var.data_bucket

  tags = local.common_tags
}

# Athena module
module "athena" {
  source = "../../modules/athena"

  environment                  = var.environment
  query_result_retention_days = 30

  tags = local.common_tags
}

# ECR module
module "ecr" {
  source = "../../modules/ecr"

  max_image_count = 15

  tags = local.common_tags
}

# ALB module
module "alb" {
  source = "../../modules/alb"

  environment               = var.environment
  vpc_id                    = data.aws_vpc.cats.id
  public_subnet_ids         = data.aws_subnets.public.ids
  security_group_id         = module.networking.alb_security_group_id
  certificate_arn           = data.aws_acm_certificate.garfield.arn
  enable_deletion_protection = true

  tags = local.common_tags
}

# ECS module
module "ecs" {
  source = "../../modules/ecs"

  environment          = var.environment
  aws_region           = var.aws_region
  ecr_repository_url   = module.ecr.repository_url
  image_tag            = var.image_tag
  task_cpu             = 512
  task_memory          = 1024
  desired_count        = 2
  execution_role_arn   = module.iam.ecs_task_execution_role_arn
  task_role_arn        = module.iam.ecs_task_role_arn
  private_subnet_ids   = data.aws_subnets.private.ids
  security_group_id    = module.networking.ecs_security_group_id
  target_group_arn     = module.alb.target_group_arn
  alb_listener_arn     = module.alb.listener_arn
  athena_database      = var.athena_database
  athena_output_bucket = "s3://${module.athena.output_bucket_name}/"
  llm_provider         = var.llm_provider
  bedrock_model        = var.bedrock_model
  log_level            = "INFO"
  log_retention_days   = 30

  tags = local.common_tags
}

locals {
  common_tags = {
    Environment = var.environment
    Project     = "Garfield"
    ManagedBy   = "Terraform"
  }
}
