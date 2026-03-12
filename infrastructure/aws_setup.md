### AWS Setup Guide

This document summarises the AWS resources required to run the Sales & Support Bot backend.

### Core Services

- **Amazon Bedrock**: foundation model for LLM inference and Knowledge Bases.
- **Amazon S3**: raw document storage feeding Bedrock Knowledge Bases.
- **Amazon OpenSearch (or OpenSearch Serverless)**: vector index backing the knowledge base.
- **Amazon Bedrock Knowledge Bases**: RAG retrieval over ingested content.
- **Amazon Bedrock Agents**: optional agentic orchestration (tools, workflows).
- **AWS Lambda**: serverless hosting for the FastAPI app (via a Lambda adapter).
- **Amazon API Gateway**: public HTTPS interface for the FastAPI endpoints.
- **Amazon CloudWatch**: centralised logging and metrics.
- **AWS IAM**: least-privilege roles for Lambda, Bedrock, S3, and OpenSearch.

### High‑Level Steps

1. **Create S3 Bucket**
   - Create a bucket (e.g. `acme-sales-support-kb`) in your target region.
   - Enable server-side encryption (SSE-S3 or SSE-KMS).

2. **Provision OpenSearch**
   - Create an OpenSearch Serverless collection or domain.
   - Configure network/security (VPC access or public with IP restrictions).

3. **Create Bedrock Knowledge Base**
   - Use the AWS console or `scripts/create_knowledge_base.py`.
   - Point it at the OpenSearch collection/domain and your S3 bucket.
   - Store the resulting knowledge base ID as `BEDROCK_KB_ID`.

4. **Configure Bedrock Agents (Optional, for managed orchestration)**
   - In the Bedrock console, create one Agent for Sales and one for Support.
   - Attach your Knowledge Base and define tools that map to your CRM and ticket APIs.
   - For this codebase, the same tools are implemented in `app/tools`; you can either:
     - Call the external APIs directly from the app (current implementation), or
     - Let a Bedrock Agent call them, and invoke the Agent via `invoke_agent`.

5. **Create IAM Roles**
   - See `iam_roles.md` for detailed policies.
   - At minimum:
     - **Lambda execution role**: `lambda.amazonaws.com` trust, with permissions for:
       - `bedrock:InvokeModel`
       - `bedrock:Retrieve`
       - `bedrock:InvokeAgent` (if using Agents)
       - `s3:GetObject`, `s3:PutObject` on your bucket
       - `logs:CreateLogGroup`, `logs:CreateLogStream`, `logs:PutLogEvents`

6. **Wire Up API Gateway + Lambda**
   - Package the FastAPI app into a Lambda deployment (see `README.md`).
   - Create an HTTP API in API Gateway and integrate it with the Lambda.
   - Configure routes: `POST /chat`, `POST /upload-document`, `POST /create-lead`, `POST /create-ticket`, `GET /health`.

7. **Observability**
   - Logs from the app are written as JSON to stdout and captured by CloudWatch Logs.
   - Add CloudWatch metrics and alarms on error rates and latency as needed.

