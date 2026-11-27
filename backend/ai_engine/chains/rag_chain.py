"""LCEL RAG chain: pgvector retriever -> prompt -> Ollama -> JSON parser."""

from __future__ import annotations

from langchain_core.output_parsers import JsonOutputParser
from langchain_core.runnables import RunnablePassthrough

from ai_engine.models.llm import llm
from ai_engine.prompts.prompt_template import RAG_PROMPT
from ai_engine.vectorstores.supabase_store import retriever


def format_docs(docs):
    if isinstance(docs, str):
        return docs
    return "\n\n".join(getattr(doc, "page_content", str(doc)) for doc in docs)


rag_chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | RAG_PROMPT
    | llm
    | JsonOutputParser()
)
