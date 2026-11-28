"""LCEL question-generation chain (prompt | Ollama | JSON parser), without vector lookup.

Failures propagate to the caller; no hard-coded fallback question is produced here.
"""

from __future__ import annotations

from langchain_core.output_parsers import JsonOutputParser

from ai_engine.models.llm import llm
from ai_engine.prompts.question_prompt import QUESTION_PROMPT

question_chain = QUESTION_PROMPT | llm | JsonOutputParser()
