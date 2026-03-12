from __future__ import annotations

import argparse

from loguru import logger

from app.ingestion.document_loader import upload_directory_to_s3


def main() -> None:
    """
    CLI script to bulk-upload local documents into the configured S3 bucket.
    """

    parser = argparse.ArgumentParser(description="Upload documents to S3 for RAG.")
    parser.add_argument("directory", help="Local directory containing documents.")
    parser.add_argument(
        "--prefix", default="ingestion", help="S3 key prefix under which to store files."
    )
    args = parser.parse_args()

    logger.info("Starting bulk upload", extra={"directory": args.directory, "prefix": args.prefix})
    keys = upload_directory_to_s3(args.directory, args.prefix)
    logger.info("Uploaded documents", extra={"count": len(keys)})


if __name__ == "__main__":
    main()

