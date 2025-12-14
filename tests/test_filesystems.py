from __future__ import annotations

import io
from pathlib import Path

import boto3
import pytest
from botocore.stub import Stubber

from ingress.filesystems.local_fs import LocalFileSystem
from ingress.filesystems.s3_fs import S3FileSystem


def test_local_fs_write_bytes(tmp_path: Path):
    fs = LocalFileSystem.from_config({"type": "local", "base_path": str(tmp_path)})
    obj = fs.write_bytes("raw/a/b/test.json", b'{"x":1}', content_type="application/json")
    assert Path(obj.uri).exists()
    assert Path(obj.uri).read_bytes() == b'{"x":1}'


def test_local_fs_write_stream(tmp_path: Path):
    fs = LocalFileSystem.from_config({"type": "local", "base_path": str(tmp_path)})
    obj = fs.write_stream("raw/a/b/test.bin", io.BytesIO(b"hello"))
    assert Path(obj.uri).read_bytes() == b"hello"
    assert obj.size_bytes == 5


def test_s3_fs_write_bytes_put_object():
    client = boto3.client("s3", region_name="us-east-1")
    stubber = Stubber(client)
    fs = S3FileSystem(bucket="my-bucket", prefix="pfx", client=client)

    stubber.add_response(
        "put_object",
        service_response={},
        expected_params={"Bucket": "my-bucket", "Key": "pfx/raw/x.json", "Body": b"data", "ContentType": "text/plain"},
    )

    with stubber:
        obj = fs.write_bytes("raw/x.json", b"data", content_type="text/plain")
    assert obj.uri == "s3://my-bucket/pfx/raw/x.json"
    assert obj.size_bytes == 4
