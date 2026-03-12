### IAM Roles and Policies

This document outlines the minimum IAM roles and policies required to run the Sales & Support Bot backend on AWS.

### 1. Lambda Execution Role

**Trust policy** (principal: `lambda.amazonaws.com`).

**Inline policy (example)**:

- **Bedrock access**
  - `bedrock:InvokeModel` on the chosen foundation model ARNs.
  - `bedrock:Retrieve` on the Knowledge Base.
  - `bedrock:InvokeAgent` if you use Bedrock Agents.

- **S3 access**
  - `s3:GetObject`, `s3:PutObject` on the ingestion bucket.

- **CloudWatch Logs**
  - `logs:CreateLogGroup`
  - `logs:CreateLogStream`
  - `logs:PutLogEvents`

- **OpenSearch (if accessed directly)**
  - `es:ESHttpGet`, `es:ESHttpPost` on the OpenSearch collection/endpoint.

### 2. Knowledge Base Access Role

When creating the Bedrock Knowledge Base, you must supply an IAM role ARN that:

- Allows Bedrock to read from the S3 bucket containing your documents.
- Allows Bedrock to write vectors and metadata into your OpenSearch collection/domain.

Example permissions:

- `s3:GetObject`, `s3:ListBucket` on the ingestion bucket.
- `es:ESHttpPost`, `es:ESHttpPut`, `es:ESHttpGet` on the OpenSearch collection.

### 3. Optional Agent Execution Roles

If you define external tools for Bedrock Agents to call (e.g. CRM, ticket APIs), you may:

- Expose those tools via API Gateway endpoints secured by IAM or custom auth.
- Grant the Agent execution role permission to call those APIs.

### 4. Least Privilege Guidance

- Scope resources by ARN wherever possible (specific buckets, collections, models).
- Avoid wildcard `*` permissions except where necessary for logs.
- Use separate roles for Lambda and Knowledge Base to avoid privilege creep.

