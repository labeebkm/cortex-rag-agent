from __future__ import annotations

import argparse

import boto3
from botocore.config import Config
from loguru import logger

from app.config import settings


def main() -> None:
    """
    One-time helper script to create a Bedrock Knowledge Base backed by
    Amazon S3 and an OpenSearch index.

    In production you may prefer CloudFormation/Terraform or the AWS console
    instead of this script, but it documents the required wiring.
    """

    parser = argparse.ArgumentParser(description="Create a Bedrock Knowledge Base.")
    parser.add_argument("--name", required=True, help="Knowledge base name.")
    parser.add_argument("--description", default="Sales & Support KB")
    parser.add_argument("--role-arn", required=True, help="IAM role ARN for KB access.")
    parser.add_argument(
        "--opensearch-index",
        required=True,
        help="Name of the OpenSearch index or collection.",
    )
    args = parser.parse_args()

    config = Config(region_name=settings.aws_region)
    kb_client = boto3.client("bedrock-agent", region_name=settings.aws_region, config=config)

    logger.info("Creating knowledge base", extra={"name": args.name})

    response = kb_client.create_knowledge_base(
        name=args.name,
        description=args.description,
        roleArn=args.role_arn,
        knowledgeBaseConfiguration={
            "type": "VECTOR",
            "vectorKnowledgeBaseConfiguration": {
                "embeddingModelArn": f"arn:aws:bedrock:{settings.aws_region}::foundation-model/{settings.bedrock_model_id}",
            },
        },
        storageConfiguration={
            "type": "OPENSEARCH_SERVERLESS",
            "opensearchServerlessConfiguration": {
                "collectionArn": args.opensearch_index,
                "vectorIndexName": "kb-index",
                "fieldMapping": {
                    "vectorField": "bedrock-embedding",
                    "textField": "text",
                    "metadataField": "metadata",
                },
            },
        },
    )

    kb_id = response["knowledgeBase"]["knowledgeBaseId"]
    logger.info("Knowledge base created", extra={"kb_id": kb_id})
    print(kb_id)


if __name__ == "__main__":
    main()

