"""LCEL evaluation chain (prompt | Ollama | JSON parser).

Kept for callers that use LangChain composition. Failures propagate; there is
no hard-coded "fallback" evaluation here. The application path uses
:class:`ai_engine.services.evaluation_service.EvaluationService`, which adds
schema validation.
"""

from __future__ import annotations

from langchain_core.output_parsers import JsonOutputParser

from ai_engine.models.llm import llm
from ai_engine.prompts.evaluation_prompt import EVALUATION_PROMPT

evaluation_chain = EVALUATION_PROMPT | llm | JsonOutputParser()
