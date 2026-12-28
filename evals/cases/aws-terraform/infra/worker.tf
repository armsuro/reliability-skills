resource "aws_sqs_queue" "payouts" {
  name                       = "payouts"
  visibility_timeout_seconds = 30
}

resource "aws_sqs_queue" "receipts_dead" { name = "receipts-dead" }

resource "aws_sqs_queue" "receipts" {
  name                       = "receipts"
  visibility_timeout_seconds = 180
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.receipts_dead.arn
    maxReceiveCount     = 5
  })
}

variable "lambda_role_arn" { type = string }

resource "aws_lambda_function" "payouts" {
  function_name = "payouts"
  role          = var.lambda_role_arn
  runtime       = "python3.12"
  handler       = "payouts.handler"
  filename      = "build/payouts.zip"
  timeout       = 120
}

resource "aws_lambda_event_source_mapping" "payouts" {
  event_source_arn = aws_sqs_queue.payouts.arn
  function_name    = aws_lambda_function.payouts.arn
  batch_size       = 1
}
