"""Tests for AWS client factory."""


def test_s3_client_uses_endpoint_url():
    """S3 client factory should apply endpoint_url for LocalStack."""
    from veridian.core.aws import create_s3_client

    client = create_s3_client(
        region="ap-northeast-1",
        endpoint_url="http://localhost:4566",
    )
    assert client is not None
    assert client.meta.endpoint_url == "http://localhost:4566"


def test_sqs_client_uses_endpoint_url():
    """SQS client factory should apply endpoint_url for LocalStack."""
    from veridian.core.aws import create_sqs_client

    client = create_sqs_client(
        region="ap-northeast-1",
        endpoint_url="http://localhost:4566",
    )
    assert client is not None
    assert client.meta.endpoint_url == "http://localhost:4566"


def test_s3_client_no_endpoint():
    """S3 client without endpoint_url should use AWS defaults."""
    from veridian.core.aws import create_s3_client

    client = create_s3_client(region="ap-northeast-1")
    assert client is not None
    # When no endpoint_url is passed, the client uses the default AWS endpoint
    assert client.meta.region_name == "ap-northeast-1"
