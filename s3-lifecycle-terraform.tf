# S3 Lifecycle Rule using Terraform
# This will automatically delete objects in the temp/ folder after 1 day

resource "aws_s3_bucket_lifecycle_configuration" "temp_files_expiration" {
  bucket = "project-file-sharer"

  rule {
    id     = "DeleteTempFilesAfter1Day"
    status = "Enabled"

    filter {
      prefix = "temp/"
    }

    expiration {
      days = 1
    }
  }
}

