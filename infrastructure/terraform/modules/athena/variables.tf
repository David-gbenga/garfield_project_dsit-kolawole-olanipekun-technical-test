variable "environment" {
  description = "Environment name"
  type        = string
}

variable "query_result_retention_days" {
  description = "Days to retain Athena query results"
  type        = number
  default     = 7
}

variable "tags" {
  description = "Common tags"
  type        = map(string)
  default     = {}
}
