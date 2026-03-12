from __future__ import annotations

from typing import Any, Dict, List

from loguru import logger
from opensearchpy import OpenSearch

from app.config import settings
from app.models.response_models import RetrievedDocument
from app.services.bedrock_service import bedrock_client


class RAGService:
    """
    Implements Retrieval-Augmented Generation over Bedrock Knowledge Bases
    and an underlying OpenSearch vector index.

    Typical flow:
    User question -> retrieve top-k docs -> build augmented prompt -> LLM.
    """

    def __init__(self) -> None:
        self.kb_id = settings.bedrock_kb_id
        self.opensearch_client = (
            self._build_opensearch_client(settings.opensearch_endpoint)
            if settings.opensearch_endpoint
            else None
        )

    @staticmethod
    def _build_opensearch_client(endpoint: str) -> OpenSearch:
        """
        Build an OpenSearch client.

        In many Bedrock Knowledge Base deployments, the KB writes embeddings
        into a managed OpenSearch Serverless collection. This client can be used
        for diagnostics or custom search flows outside the KB APIs.
        """

        logger.info("Initialising OpenSearch client", extra={"endpoint": endpoint})
        return OpenSearch(
            hosts=[{"host": endpoint, "port": 443}],
            use_ssl=True,
            verify_certs=True,
        )

    def retrieve_documents(self, query: str, top_k: int = 5) -> List[RetrievedDocument]:
        """
        Retrieve relevant documents via Bedrock Knowledge Bases.

        This is the primary retrieval method; the underlying index is OpenSearch.
        """

        if not self.kb_id:
            logger.warning(
                "No BEDROCK_KB_ID configured; RAG retrieval disabled",
                extra={"query": query},
            )
            return []

        raw_results = bedrock_client.retrieve_from_knowledge_base(
            kb_id=self.kb_id,
            query=query,
            top_k=top_k,
        )

        documents: List[RetrievedDocument] = []
        for item in raw_results:
            metadata: Dict[str, Any] = item.get("metadata") or {}
            doc = RetrievedDocument(
                id=item.get("content", {}).get("document", {}).get("id", "unknown"),
                title=metadata.get("title"),
                source=metadata.get("source"),
                score=item.get("score"),
                metadata=metadata,
            )
            documents.append(doc)

        return documents

    def build_augmented_prompt(
        self,
        user_query: str,
        documents: List[RetrievedDocument],
    ) -> str:
        """
        Build a prompt that includes both the user question and retrieved context.

        The LLM is instructed to ground its answer strictly in these documents.
        """

        context_chunks: List[str] = []
        for doc in documents:
            meta_str = f"title={doc.title or ''} source={doc.source or ''}"
            context_chunks.append(f"[{meta_str}] {doc.metadata or {}}")

        context_block = "\n\n".join(context_chunks) if context_chunks else "No context."

        prompt = (
            "You are a helpful enterprise assistant. Use ONLY the context "
            "provided below to answer the user's question. If the context does "
            "not contain the answer, say you are not certain and suggest the "
            "user contact a human representative.\n\n"
            f"Context:\n{context_block}\n\n"
            f"User question:\n{user_query}\n\n"
            "Grounded answer:"
        )
        return prompt


rag_service = RAGService()
