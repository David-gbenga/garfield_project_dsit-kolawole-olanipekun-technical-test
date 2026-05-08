# Infrastructure

This directory contains all infrastructure-as-code for deploying Garfield to AWS.

## Overview

Garfield deploys to AWS using:
- **ECS/Fargate** - Container orchestration
- **ALB** - Load balancing and TLS termination
- **Athena** - SQL query execution
- **S3** - Query results storage
- **CloudWatch** - Logging and monitoring

## Local Development

### Using Docker Compose

```bash
# Build and run locally
cd infrastructure/docker
docker-compose up --build

# Test the API
curl http://localhost:8000/
curl -X POST http://localhost:8000/chat -H "Content-Type: application/json" -d '{"question":"test"}'
```

### Using LocalStack (Mock AWS)

LocalStack provides local AWS service mocks for testing integrations:

```bash
# Start LocalStack
docker-compose up localstack

# Create mock Athena resources
aws --endpoint-url=http://localhost:4566 athena create-work-group --name garfield-dev
aws --endpoint-url=http://localhost:4566 s3 mb s3://garfield-query-results-dev
```

## Infrastructure Layout

```
infrastructure/
├── docker/              # Container definitions
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── .dockerignore
├── terraform/           # Terraform IaC
│   ├── modules/        # Reusable Terraform modules
│   │   ├── ecs/        # ECS cluster, service, task definition
│   │   ├── alb/        # Application Load Balancer
│   │   ├── networking/ # VPC, subnets, security groups
│   │   ├── athena/     # Athena workgroup, output bucket
│   │   └── iam/        # IAM roles and policies
│   ├── environments/   # Environment-specific configs
│   │   ├── dev/
│   │   ├── preprod/
│   │   └── prod/
│   └── shared/         # Shared resources (e.g., S3 for Terraform state)
└── README.md           # This file
```

## Terraform Usage

### Prerequisites

```bash
# Install Terraform
brew install terraform  # macOS
# or download from https://www.terraform.io/downloads

# Configure AWS credentials
export AWS_REGION=eu-west-2
aws configure
```

### Deploy to Dev

```bash
cd terraform/environments/dev

# Initialize Terraform
terraform init

# Preview changes
terraform plan

# Apply changes
terraform apply
```

### Deploy to Preprod/Prod

Same as dev, but use the appropriate environment directory and **ensure you review the plan carefully**.

## CI/CD

See `.github/workflows/` for automated deployment pipelines:
- `deploy-dev.yml` - Auto-deploy main branch to dev
- `deploy-preprod.yml` - Deploy tagged releases to preprod
- `deploy-prod.yml` - Manually triggered production deployments

## Architecture Decisions

### Why ECS Fargate?
- Serverless container orchestration (no EC2 management)
- Scales to zero when not in use
- Simple deployment model

### Why Athena?
- Serverless SQL query engine
- Pay-per-query pricing
- Integrates well with S3 data lakes

### Why ALB?
- HTTPS/TLS termination
- Health checks and auto-scaling integration
- Path-based routing (future: /chat, /admin, /metrics)

## Security

- All ALB ingress restricted to Zscaler IP: `3.9.56.99/32`
- ECS tasks use IAM roles with least-privilege permissions
- Secrets managed via AWS Secrets Manager
- All resources deployed in private subnets (ALB in public subnet)

## Cost Estimates

**Dev environment** (assuming light usage):
- ECS Fargate: ~$15/month (0.25 vCPU, 0.5 GB RAM)
- ALB: ~$20/month (basic)
- Athena: Pay-per-query (~$5/TB scanned)
- S3: ~$1/month (query results)
- **Total: ~$40-50/month**

**Production** (depends on traffic):
- Scale up ECS resources
- Enable ALB auto-scaling
- Consider Reserved Capacity for predictable load

## Extending Infrastructure

When adding new features, ensure you:
1. **Define Terraform modules** for new AWS resources
2. **Update IAM policies** to grant necessary permissions
3. **Add environment variables** to ECS task definition
4. **Update security groups** if new networking is needed
5. **Document changes** in this README

Example: Adding Redis cache
```
1. Create terraform/modules/elasticache/
2. Add ElastiCache module to environments/dev/main.tf
3. Update ECS security group to allow Redis port 6379
4. Add REDIS_ENDPOINT env var to task definition
5. Update this README with Redis usage
```
