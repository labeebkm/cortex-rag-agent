from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import boto3
from botocore.config import Config
from loguru import logger

from app.config import settings


class BedrockClient:
    """
    Thin wrapper around Amazon Bedrock runtime and Bedrock Knowledge Bases / Agents.

    This centralises configuration, logging, and request/response handling so the
    rest of the codebase has a clean, testable abstraction.
    """

    def __init__(
        self,
        region: str | None = None,
        model_id: str | None = None,
    ) -> None:
        region = region or settings.aws_region
        self.model_id = model_id or settings.bedrock_model_id

        boto_config = Config(
            region_name=region,
            retries={"max_attempts": 3, "mode": "standard"},
            read_timeout=60,
        )

        self.runtime = boto3.client(
            "bedrock-runtime", region_name=region, config=boto_config
        )
        self.agents_runtime = boto3.client(
            "bedrock-agent-runtime", region_name=region, config=boto_config
        )

    def invoke_llm(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_tokens: int = 1024,
        temperature: float = 0.3,
    ) -> str:
        """
        Invoke the underlying LLM on Bedrock using the Claude messages API format.

        This method intentionally keeps the request body generic so it can be reused
        by both sales and support bots with different prompts.
        """

        logger.info("Invoking Bedrock model", extra={"model_id": self.model_id})

        messages: List[Dict[str, Any]] = [
            {"role": "user", "content": [{"type": "text", "text": prompt}]}
        ]
        if system_prompt:
            messages.insert(
                0,
                {
                    "role": "system",
                    "content": [{"type": "text", "text": system_prompt}],
                },
            )

        body = {
            "modelId": self.model_id,
            "input": {
                "messages": messages,
            },
            "toolConfig": {"tools": []},
            "additionalModelRequestFields": {
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        }

        response = self.runtime.invoke_model(
            modelId=self.model_id,
            body=json.dumps(
                {
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                }
            ),
        )

        raw_body = response.get("body").read()
        parsed = json.loads(raw_body)

        # Claude-style response: take the first text block from the assistant.
        content_blocks = parsed.get("content") or parsed.get("output_text") or []
        if isinstance(content_blocks, list):
            for block in content_blocks:
                if isinstance(block, dict) and block.get("type") == "text":
                    return block.get("text", "")

        # Fallback for other model formats.
        return parsed.get("completion", "")

    def retrieve_from_knowledge_base(
        self,
        kb_id: str,
        query: str,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve documents from a Bedrock Knowledge Base.

        The actual vector index backing the KB can be Amazon OpenSearch as
        configured on the AWS side. This function only needs the KB id.
        """

        logger.info(
            "Retrieving from knowledge base",
            extra={"kb_id": kb_id, "top_k": top_k},
        )

        response = self.agents_runtime.retrieve(
            knowledgeBaseId=kb_id,
            retrievalQuery={"text": query},
            retrievalConfiguration={"vectorSearchConfiguration": {"numberOfResults": top_k}},
        )

        return response.get("retrievalResults", [])

    def invoke_bedrock_agent(
        self,
        agent_id: str,
        session_id: str,
        input_text: str,
    ) -> Dict[str, Any]:
        """
        Optional integration point for Amazon Bedrock Agents.

        In many architectures the conversational agent orchestration is delegated
        entirely to a Bedrock Agent configured in the AWS console. This wrapper
        provides a clean bridge so the FastAPI app can invoke such agents if used.
        """

        logger.info(
            "Invoking Bedrock Agent",
            extra={"agent_id": agent_id, "session_id": session_id},
        )

        response = self.agents_runtime.invoke_agent(
            agentId=agent_id,
            sessionId=session_id,
            inputText=input_text,
        )

        # The streamed response contains events; here we collect them into a dict
        # for simplicity. For production streaming, adapt to your UI layer.
        result: Dict[str, Any] = {"events": []}
        for event in response.get("completion", []):
            result["events"].append(event)
        return result


bedrock_client = BedrockClient()
