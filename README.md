### Sales & Support Bot Backend (FastAPI + AWS Bedrock)

Production-ready backend for a **Sales Bot** and **Customer Support Bot** built with **FastAPI** and integrated with **Amazon Bedrock**, **Bedrock Knowledge Bases**, **Amazon S3**, and **Amazon OpenSearch**. The project is structured for deployment on **AWS Lambda** or as a container.

---

### Features

- **Two chatbot modes**
  - **Sales Bot**: answers product/service questions, suggests solutions, captures leads via a CRM API tool.
  - **Support Bot**: answers troubleshooting questions, retrieves manuals, suggests fixes, opens support tickets via an API tool.
- **RAG architecture**
  - Documents → S3 → Bedrock Knowledge Base → OpenSearch vectors → Retrieval → LLM response.
- **Agentic workflow**
  - User query → Agent orchestration → RAG retrieval → Optional tool calls (CRM/Tickets) → Response.
- **AWS-native**
  - Uses Amazon Bedrock (LLM + KBs), S3, OpenSearch, Lambda, API Gateway, CloudWatch, and IAM.

---

### Project Structure

- **app/**
  - `main.py`: FastAPI app factory, logging setup, CORS, health check.
  - `config.py`: central environment configuration.
  - **api/**
    - `chat.py`: `POST /chat` endpoint, routes to Sales/Support agents.
    - `upload.py`: `POST /upload-document` endpoint, uploads docs to S3.
  - **services/**
    - `bedrock_service.py`: Bedrock runtime + Knowledge Base + Agent wrappers.
    - `rag_service.py`: RAG retrieval logic and augmented prompt building.
    - `agent_service.py`: high-level orchestration between bots and tools.
  - **agents/**
    - `sales_agent.py`: Sales bot workflow (RAG + optional CRM tool).
    - `support_agent.py`: Support bot workflow (RAG + optional ticket tool).
  - **tools/**
    - `crm_tool.py`: wrapper for CRM "create lead" API.
    - `ticket_tool.py`: wrapper for ticketing "create ticket" API.
  - **ingestion/**
    - `document_loader.py`: local file loading and S3 upload helpers.
    - `website_crawler.py`: simple website crawler for documentation pages.
    - `chunking.py`: text chunking utilities for embeddings.
  - **models/**
    - `request_models.py`: Pydantic request models (chat, upload, lead, ticket).
    - `response_models.py`: Pydantic response models.

- **infrastructure/**
  - `aws_setup.md`: AWS resources and wiring overview.
  - `iam_roles.md`: IAM roles and minimum policies.

- **scripts/**
  - `create_knowledge_base.py`: helper to create a Bedrock Knowledge Base with OpenSearch.
  - `upload_documents.py`: bulk-upload local documents to S3.

---

### Environment Configuration

Set the following environment variables (e.g. in Lambda configuration, Docker, or `.env`):

- **Core**
  - `AWS_REGION`: e.g. `us-east-1`
  - `BEDROCK_MODEL_ID`: e.g. `anthropic.claude-3-sonnet-20240229-v1:0`
  - `BEDROCK_KB_ID`: ID of the Bedrock Knowledge Base used for RAG
  - `S3_BUCKET_NAME`: S3 bucket used for document ingestion
  - `OPENSEARCH_ENDPOINT`: OpenSearch endpoint (for diagnostics/direct queries)

- **External Tools**
  - `CRM_API_BASE_URL`, `CRM_API_KEY`
  - `TICKET_API_BASE_URL`, `TICKET_API_KEY`

- **App**
  - `ENVIRONMENT` (optional): `local`, `staging`, `prod`
  - `LOG_LEVEL` (optional): `INFO`, `DEBUG`, etc.

---

### API Endpoints

- **POST `/chat`**
  - **Body** (`ChatRequest`):
    - `bot_type`: `"sales"` or `"support"`.
    - `message`: user question.
    - `session_id` (optional).
    - `metadata` (optional) – may include:
      - `user_email`, `user_name`, `company`, `product`
      - `auto_capture_leads` (bool, Sales bot)
      - `auto_create_ticket` (bool, Support bot)
  - **Response** (`ChatResponse`):
    - `answer`: LLM answer.
    - `retrieved_documents`: context used (from KB/OpenSearch).
    - `tool_calls`: any CRM/ticket tool invocations.

- **POST `/upload-document`**
  - **Form-Data**:
    - `file`: document file.
    - `source`: logical source (default `manual-upload`).
    - `product_line` (optional).
  - Uploads file into S3 with metadata; KB sync is handled by a separate pipeline.

- **POST `/create-lead`** and **POST `/create-ticket`**
  - These behaviours are exposed via the tools in `app/tools` and typically called by the agent logic.
  - If you also want direct REST endpoints, you can easily add thin wrappers around the tools in `app/api`.

---

### Example Prompts

- **Sales Bot System Prompt** (see `app/agents/sales_agent.py`):
  - Positions the bot as an expert B2B sales assistant.
  - Instructs it to map customer needs to services, qualify leads, and suggest creating a lead when appropriate.

- **Support Bot System Prompt** (see `app/agents/support_agent.py`):
  - Positions the bot as an expert technical support assistant.
  - Instructs it to use manuals/troubleshooting guides and to propose opening a support ticket for unresolved issues.

---

### RAG Architecture Explained

1. **Ingestion**
   - Raw documents are stored in S3 (e.g. manuals, FAQs, pricing sheets).
   - Optional web docs are crawled via `website_crawler.py`, chunked, and saved to S3.

2. **Knowledge Base + OpenSearch**
   - Bedrock Knowledge Bases index documents, compute embeddings, and store vectors in OpenSearch.
   - `BEDROCK_KB_ID` references this KB from the application.

3. **Retrieval + Generation**
   - The bot receives a query and calls `RAGService.retrieve_documents`.
   - Retrieved context is composed into an augmented prompt.
   - The prompt is passed to Bedrock (`bedrock_service.invoke_llm`) to generate a grounded answer.

---

### Agent Workflow

1. User sends a message to `POST /chat` with `bot_type="sales"` or `"support"`.
2. `AgentService` routes to the respective agent (`sales_agent` or `support_agent`).
3. Agent performs RAG retrieval via the Knowledge Base.
4. Agent calls Bedrock LLM with an augmented prompt and bot-specific system prompt.
5. Agent may trigger external tools:
   - Sales: `crm_tool.create_lead`
   - Support: `ticket_tool.create_ticket`
6. Aggregated response (answer + retrieved docs + tool calls) is returned to the client.

If you prefer fully managed orchestration, you can configure Bedrock Agents with equivalent tools and invoke them through `BedrockClient.invoke_bedrock_agent`.

---

### Running Locally

1. **Install dependencies**

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

2. **Set environment variables**

```bash
set AWS_REGION=us-east-1
set BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
set BEDROCK_KB_ID=kb-xxxxxxxx
set S3_BUCKET_NAME=acme-sales-support-kb
set OPENSEARCH_ENDPOINT=your-opensearch-endpoint
```

3. **Run FastAPI with Uvicorn**

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

4. **Test**
   - Open `http://localhost:8000/docs` for interactive Swagger UI.
   - Use `POST /chat` and `POST /upload-document`.

---

### Deploying to AWS Lambda

1. **Package the app**
   - Use a Lambda adapter such as:
     - `aws-lambda-web-adapter` (recommended), or
     - `mangum` (ASGI → Lambda bridge).
   - Bundle app code and dependencies into a ZIP or Lambda container image.

2. **Create Lambda function**
   - Runtime: Python 3.11.
   - Handler:
     - If using a generic web adapter, follow its handler instructions.
     - If using Mangum, create a `lambda_handler.py` that wraps `app.main.app`.
   - Attach the Lambda execution IAM role (see `iam_roles.md`).
   - Configure environment variables as described above.

3. **Create API Gateway HTTP API**
   - Integrate it with the Lambda function.
   - Configure routes `/chat`, `/upload-document`, `/create-lead`, `/create-ticket`, `/health`.

4. **Verify**
   - Call `GET /health` to verify deployment.
   - Monitor CloudWatch Logs for JSON-structured logs from Loguru.

---

### Containerised Deployment

1. **Create a Dockerfile** (example outline):

```dockerfile
FROM public.ecr.aws/lambda/python:3.11
COPY . ${LAMBDA_TASK_ROOT}
RUN pip install -r requirements.txt
CMD [\"app.main.app\"]
```

2. **Build and push image**
   - Push to Amazon ECR.

3. **Create Lambda from container image**
   - Point Lambda to the ECR image.
   - Configure environment and IAM as before.

---

### Notes on CloudWatch Logging

- `app/main.py` configures Loguru to:
  - Emit logs to stdout in JSON format (`serialize=True`).
  - Integrate with the standard `logging` module.
- Lambda automatically ships stdout/stderr to CloudWatch Logs, where you can:
  - Filter by fields like `level`, `message`, and custom `extra` fields.

