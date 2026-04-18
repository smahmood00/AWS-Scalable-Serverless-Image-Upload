#!/bin/bash
# Runs automatically inside LocalStack when it becomes healthy.
# LocalStack picks up any script mounted at /etc/localstack/init/ready.d/

set -e

echo ">>> Creating S3 bucket 'images-local'..."
awslocal s3 mb s3://images-local

awslocal s3api put-bucket-cors \
  --bucket images-local \
  --cors-configuration '{
    "CORSRules": [{
      "AllowedHeaders": ["*"],
      "AllowedMethods": ["GET", "PUT", "POST", "DELETE"],
      "AllowedOrigins": ["*"],
      "ExposeHeaders": ["ETag"]
    }]
  }'

echo ">>> LocalStack ready."
