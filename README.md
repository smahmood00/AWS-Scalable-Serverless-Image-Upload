# Scalable Serverless Image Upload

A FastAPI image upload service that runs anywhere: locally, in Docker with LocalStack, or deployed to AWS as a Lambda function behind API Gateway.

Images are stored in S3, metadata in DynamoDB. The same codebase works in all three environments — only the environment variables change.

## Features

- Upload, retrieve, list, and delete images via a REST API
- File validation (MIME type, extension, size)
- Presigned S3 URLs for downloads
- Filter images by user or tag
- Runs locally (uvicorn), in Docker with LocalStack, or on AWS Lambda
- Fully-typed Pydantic models, pytest test suite with `moto`

## Architecture

```
Client ──HTTP──▶ API Gateway ──▶ Lambda (FastAPI + Mangum)
                                    │
                                    ├──▶ S3           (image bytes)
                                    └──▶ DynamoDB     (metadata)
```

Locally, uvicorn replaces Lambda + API Gateway and LocalStack replaces S3 + DynamoDB.

## Project layout

```
src/
  main.py                 FastAPI app and Lambda handler
  models/image_model.py   Pydantic request/response models
  services/
    image_service.py      Core business logic
    metadata_service.py   DynamoDB-backed metadata store
  utils/
    s3_client.py          boto3 S3 wrapper
    dynamodb_client.py    boto3 DynamoDB wrapper
    validators.py         Upload validation
tests/                    pytest suite (moto mocks)
infrastructure/
  setup-localstack.sh     Provisions S3 + DynamoDB inside LocalStack
Dockerfile                API container image
docker-compose.yml        API + LocalStack stack
serverless.yml            AWS deployment (Lambda, API Gateway, S3, DynamoDB, IAM)
```

## Requirements

- Python 3.11+
- Docker Desktop (for local integration with LocalStack)
- AWS CLI and Serverless Framework v3 (only for AWS deployment)
- An AWS account with a deploy-capable IAM user (only for AWS deployment)

## Quick start

### 1. Run locally with uvicorn

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn src.main:app --reload
```

The API will be at http://localhost:8000. Interactive docs at http://localhost:8000/docs.

> Note: without LocalStack running, S3 and DynamoDB calls will fail. Use step 2 for a full local stack.

### 2. Run the full stack with Docker + LocalStack

```bash
docker compose up --build
```

This starts LocalStack (S3 + DynamoDB) and the FastAPI API together. The `setup-localstack.sh` script provisions the bucket and table automatically.

### 3. Deploy to AWS

```bash
npm install
serverless deploy --stage prod
```

Serverless Framework provisions the Lambda, API Gateway, S3 bucket, DynamoDB table, and IAM role. The endpoint URL is printed at the end.

To tear everything down:

```bash
serverless remove --stage prod
```

## API

| Method | Path                | Description                              |
| ------ | ------------------- | ---------------------------------------- |
| GET    | `/health`           | Health check                             |
| POST   | `/images`           | Upload an image (multipart form)         |
| GET    | `/images`           | List images; filter by `user_id`, `tag`  |
| GET    | `/images/{id}`      | Fetch metadata with presigned download URL |
| DELETE | `/images/{id}`      | Delete image and metadata                |

### Upload example

```bash
curl -X POST http://localhost:8000/images \
  -F "file=@photo.jpg" \
  -F "user_id=alice" \
  -F "title=Sunset" \
  -F "tags=nature,sky"
```

### Validation rules

- Allowed MIME types: `image/jpeg`, `image/png`, `image/gif`, `image/webp`
- File size: 1 KB minimum, 10 MB maximum

## Environment variables

| Variable                 | Purpose                                       |
| ------------------------ | --------------------------------------------- |
| `AWS_ENDPOINT_URL`       | LocalStack endpoint; unset for real AWS       |
| `AWS_BUCKET_NAME`        | S3 bucket name                                |
| `DYNAMODB_TABLE_NAME`    | DynamoDB table name                           |
| `AWS_ACCESS_KEY_ID`      | AWS credential (use `test` for LocalStack)    |
| `AWS_SECRET_ACCESS_KEY`  | AWS credential (use `test` for LocalStack)    |
| `AWS_DEFAULT_REGION`     | AWS region                                    |

See `.env.example` for local defaults.

## Testing

```bash
pytest
```

Tests use `moto` to mock S3 and DynamoDB — no Docker or network required.

## DynamoDB schema

- **Partition key**: `image_id` (string)
- **GSI `UserIndex`**: `user_id` (hash) + `created_at` (range) — powers user-scoped listing

## License

MIT
