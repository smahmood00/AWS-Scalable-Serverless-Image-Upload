#!/bin/bash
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

echo ">>> Creating DynamoDB table 'ImageMetadata'..."
awslocal dynamodb create-table \
  --table-name ImageMetadata \
  --attribute-definitions \
    AttributeName=image_id,AttributeType=S \
    AttributeName=user_id,AttributeType=S \
    AttributeName=created_at,AttributeType=S \
  --key-schema \
    AttributeName=image_id,KeyType=HASH \
  --global-secondary-indexes \
    '[{
      "IndexName": "UserIndex",
      "KeySchema": [
        {"AttributeName": "user_id", "KeyType": "HASH"},
        {"AttributeName": "created_at", "KeyType": "RANGE"}
      ],
      "Projection": {"ProjectionType": "ALL"},
      "ProvisionedThroughput": {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5}
    }]' \
  --billing-mode PROVISIONED \
  --provisioned-throughput ReadCapacityUnits=5,WriteCapacityUnits=5

echo ">>> LocalStack ready."
