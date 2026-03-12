from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List, Tuple

import boto3
from loguru import logger

from app.config import settings


def load_local_text_files(directory: str) -> List[Tuple[str, str]]:
    """
    Load all .txt and .md files from a local directory.

    Returns a list of (path, content) tuples.
    """

    base = Path(directory)
    documents: List[Tuple[str, str]] = []
    for path in base.rglob("*"):
        if path.suffix.lower() not in {".txt", ".md"}:
            continue
        try:
            content = path.read_text(encoding="utf-8")
            documents.append((str(path), content))
        except Exception as exc:  # pragma: no cover - robust ingestion
            logger.error("Failed to load local file", extra={"path": str(path), "error": str(exc)})
    return documents


def upload_file_to_s3(local_path: str, key_prefix: str = "") -> str:
    """
    Upload a single file to S3 under the given key prefix.

    Returns the S3 object key.
    """

    bucket = settings.s3_bucket_name
    if not bucket:
        raise RuntimeError("S3_BUCKET_NAME is not configured")

    s3_client = boto3.client("s3", region_name=settings.aws_region)
    filename = os.path.basename(local_path)
    key = f"{key_prefix.rstrip('/')}/{filename}" if key_prefix else filename

    logger.info(
        "Uploading file to S3",
        extra={"bucket": bucket, "key": key, "local_path": local_path},
    )
    s3_client.upload_file(local_path, bucket, key)
    return key


def upload_directory_to_s3(directory: str, key_prefix: str = "") -> List[str]:
    """
    Upload all files in a directory to S3, preserving immediate filenames.
    """

    keys: List[str] = []
    for root, _, files in os.walk(directory):
        for name in files:
            local_path = os.path.join(root, name)
            relative = os.path.relpath(local_path, directory)
            prefixed = f"{key_prefix.rstrip('/')}/{relative}" if key_prefix else relative
            key = upload_file_to_s3(local_path, prefixed)
            keys.append(key)
    return keys

