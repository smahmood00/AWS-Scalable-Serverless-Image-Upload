import atexit
import os

import boto3
import pytest
from moto import mock_aws

os.environ["AWS_ACCESS_KEY_ID"] = "test"
os.environ["AWS_SECRET_ACCESS_KEY"] = "test"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
os.environ["AWS_BUCKET_NAME"] = "images-test"
os.environ["DYNAMODB_TABLE_NAME"] = "ImageMetadata-test"
os.environ["AWS_ENDPOINT_URL"] = ""

_mock = mock_aws()
_mock.start()
atexit.register(_mock.stop)

boto3.client("s3", region_name="us-east-1").create_bucket(Bucket="images-test")

boto3.client("dynamodb", region_name="us-east-1").create_table(
    TableName="ImageMetadata-test",
    AttributeDefinitions=[
        {"AttributeName": "image_id", "AttributeType": "S"},
        {"AttributeName": "user_id", "AttributeType": "S"},
        {"AttributeName": "created_at", "AttributeType": "S"},
    ],
    KeySchema=[{"AttributeName": "image_id", "KeyType": "HASH"}],
    GlobalSecondaryIndexes=[
        {
            "IndexName": "UserIndex",
            "KeySchema": [
                {"AttributeName": "user_id", "KeyType": "HASH"},
                {"AttributeName": "created_at", "KeyType": "RANGE"},
            ],
            "Projection": {"ProjectionType": "ALL"},
            "ProvisionedThroughput": {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
        }
    ],
    BillingMode="PROVISIONED",
    ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
)


@pytest.fixture(autouse=True)
def clean_between_tests():
    s3 = boto3.client("s3", region_name="us-east-1")
    objects = s3.list_objects_v2(Bucket="images-test").get("Contents", [])
    if objects:
        s3.delete_objects(
            Bucket="images-test",
            Delete={"Objects": [{"Key": o["Key"]} for o in objects]},
        )

    table = boto3.resource("dynamodb", region_name="us-east-1").Table("ImageMetadata-test")
    items = table.scan().get("Items", [])
    with table.batch_writer() as batch:
        for item in items:
            batch.delete_item(Key={"image_id": item["image_id"]})

    yield
