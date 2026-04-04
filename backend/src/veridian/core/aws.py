"""AWS client factories with LocalStack support."""
import boto3


def create_s3_client(
    region: str = "ap-northeast-1",
    endpoint_url: str | None = None,
) -> boto3.client:
    """Create an S3 client, optionally pointing to LocalStack."""
    kwargs: dict = {"region_name": region}
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
    return boto3.client("s3", **kwargs)


def create_sqs_client(
    region: str = "ap-northeast-1",
    endpoint_url: str | None = None,
) -> boto3.client:
    """Create an SQS client, optionally pointing to LocalStack."""
    kwargs: dict = {"region_name": region}
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
    return boto3.client("sqs", **kwargs)


def create_eventbridge_client(
    region: str = "ap-northeast-1",
    endpoint_url: str | None = None,
) -> boto3.client:
    """Create an EventBridge client, optionally pointing to LocalStack."""
    kwargs: dict = {"region_name": region}
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
    return boto3.client("events", **kwargs)
