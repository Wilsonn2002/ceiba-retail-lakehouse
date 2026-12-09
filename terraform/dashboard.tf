# ============================================================
# DASHBOARD WEB - CEIBA RETAIL
# Amazon S3 privado y CloudFront HTTPS
# ============================================================

resource "aws_s3_bucket" "dashboard" {
  bucket        = "${var.prefijo}-${data.aws_caller_identity.actual.account_id}-dashboard"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "dashboard" {
  bucket = aws_s3_bucket.dashboard.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_object" "dashboard" {
  bucket = aws_s3_bucket.dashboard.id
  key    = "index.html"

  source = "${path.module}/../frontend/prototipo/dashboard_ceiba_v3.html"
  etag   = filemd5("${path.module}/../frontend/prototipo/dashboard_ceiba_v3.html")

  content_type  = "text/html; charset=utf-8"
  cache_control = "no-cache"
}

# Acceso privado de CloudFront al bucket

resource "aws_cloudfront_origin_access_control" "dashboard" {
  name                              = "${var.prefijo}-dashboard-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_distribution" "dashboard" {
  enabled             = true
  is_ipv6_enabled     = true
  default_root_object = "index.html"
  comment             = "Dashboard comercial Ceiba Retail"
  price_class         = "PriceClass_100"

  origin {
    domain_name              = aws_s3_bucket.dashboard.bucket_regional_domain_name
    origin_id                = "ceiba-dashboard"
    origin_access_control_id = aws_cloudfront_origin_access_control.dashboard.id
  }

  default_cache_behavior {
    target_origin_id       = "ceiba-dashboard"
    viewer_protocol_policy = "redirect-to-https"

    allowed_methods = ["GET", "HEAD"]
    cached_methods  = ["GET", "HEAD"]

    compress = true

    forwarded_values {
      query_string = false

      cookies {
        forward = "none"
      }
    }

    min_ttl     = 0
    default_ttl = 0
    max_ttl     = 0
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

resource "aws_s3_bucket_policy" "dashboard" {
  bucket = aws_s3_bucket.dashboard.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [{
      Sid    = "PermitirCloudFront"
      Effect = "Allow"

      Principal = {
        Service = "cloudfront.amazonaws.com"
      }

      Action   = "s3:GetObject"
      Resource = "${aws_s3_bucket.dashboard.arn}/*"

      Condition = {
        StringEquals = {
          "AWS:SourceArn" = aws_cloudfront_distribution.dashboard.arn
        }
      }
    }]
  })

  depends_on = [
    aws_s3_bucket_public_access_block.dashboard
  ]
}

output "dashboard_url" {
  description = "URL publica HTTPS del dashboard comercial"

  value = "https://${aws_cloudfront_distribution.dashboard.domain_name}"
}