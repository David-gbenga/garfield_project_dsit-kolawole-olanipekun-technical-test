# ECS cluster, service, and task definition for Garfield

resource "aws_ecs_cluster" "main" {
  name = "${var.environment}-garfield"

  setting {
    name  = "containerInsights"
    value = var.enable_container_insights ? "enabled" : "disabled"
  }

  tags = var.tags
}

resource "aws_ecs_task_definition" "garfield" {
  family                   = "${var.environment}-garfield"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = var.task_cpu
  memory                   = var.task_memory
  execution_role_arn       = var.execution_role_arn
  task_role_arn            = var.task_role_arn

  container_definitions = jsonencode([
    {
      name      = "garfield"
      image     = "${var.ecr_repository_url}:${var.image_tag}"
      essential = true

      portMappings = [
        {
          containerPort = 8000
          protocol      = "tcp"
        }
      ]

      environment = [
        {
          name  = "ENVIRONMENT"
          value = var.environment
        },
        {
          name  = "LOG_LEVEL"
          value = var.log_level
        },
        {
          name  = "AWS_REGION"
          value = var.aws_region
        },
        {
          name  = "ATHENA_DATABASE"
          value = var.athena_database
        },
        {
          name  = "ATHENA_OUTPUT_BUCKET"
          value = var.athena_output_bucket
        },
        {
          name  = "LLM_PROVIDER"
          value = var.llm_provider
        },
        {
          name  = "AWS_BEDROCK_MODEL"
          value = var.bedrock_model
        }
      ]

      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.garfield.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }

      healthCheck = {
        command     = ["CMD-SHELL", "curl -f http://localhost:8000/ || exit 1"]
        interval    = 30
        timeout     = 5
        retries     = 3
        startPeriod = 60
      }
    }
  ])

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "garfield" {
  name              = "/ecs/${var.environment}-garfield"
  retention_in_days = var.log_retention_days

  tags = var.tags
}

resource "aws_ecs_service" "garfield" {
  name            = "${var.environment}-garfield"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.garfield.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [var.security_group_id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = var.target_group_arn
    container_name   = "garfield"
    container_port   = 8000
  }

  depends_on = [var.alb_listener_arn]

  tags = var.tags
}
