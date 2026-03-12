from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from loguru import logger
import boto3

from app.config import settings
from app.models.request_models import UploadDocumentRequest
from app.models.response_models import UploadDocumentResponse


router = APIRouter(prefix="/upload-document", tags=["documents"])


@router.post("", response_model=UploadDocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    source: str = Form("manual-upload"),
    product_line: str | None = Form(None),
) -> UploadDocumentResponse:
    """
    Upload a document to S3 for ingestion into the Bedrock Knowledge Base.

    A separate ingestion pipeline (Lambda or batch job) should be configured to
    sync the S3 bucket into the Knowledge Base on a schedule or via event.
    """

    if not settings.s3_bucket_name:
        raise HTTPException(status_code=500, detail="S3 bucket is not configured")

    s3_client = boto3.client("s3", region_name=settings.aws_region)
    key_prefix = f"{source}/{product_line}" if product_line else source
    object_key = f"{key_prefix}/{file.filename}"

    try:
        logger.info(
            "Uploading document via API",
            extra={"bucket": settings.s3_bucket_name, "key": object_key},
        )
        content = await file.read()
        s3_client.put_object(
            Bucket=settings.s3_bucket_name,
            Key=object_key,
            Body=content,
            Metadata={"source": source, "product_line": product_line or ""},
        )
    except Exception as exc:
        logger.exception("Failed to upload document")
        raise HTTPException(status_code=500, detail=str(exc))

    # In many setups, a Lambda or Step Function will react to S3 events and call
    # the Bedrock KB sync APIs. Here we simply report that such a sync should start.
    kb_sync_started = bool(settings.bedrock_kb_id)

    return UploadDocumentResponse(
        document_key=object_key,
        bucket=settings.s3_bucket_name,
        knowledge_base_sync_started=kb_sync_started,
    )

