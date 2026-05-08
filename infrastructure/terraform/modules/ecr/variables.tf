variable "max_image_count" {
  description = "Maximum number of images to keep in ECR"
  type        = number
  default     = 10
}

variable "tags" {
  description = "Common tags"
  type        = map(string)
  default     = {}
}
