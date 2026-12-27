from langchain_core.prompts import ChatPromptTemplate
from rag import StructuredLLM
from schemas import GeneratedAnswer
from configs import get_settings


_GROUNDED_PROMPT="""
Answer the query using only the provided context.
If the context is missing the facts needed to answer, set abstained to True and keep the answer short.
Do not use outside knowledge.

Query:
{query}

Context:
{context}
"""


class GenerationGateway:
    """CSRAG generation related methods: grounded answers, direct answers and claim focused rewrites"""

    def __init__(self):
        self.settings=get_settings()
        self._answer_model=self.settings.answer_model
        self._rewrite_model=self.settings.rewrite_model


    def generate_grounded_answer(self, query: str, context: str)->GeneratedAnswer:
        prompt=ChatPromptTemplate(messages=_GROUNDED_PROMPT)
        formatted_prompt=prompt.format({"query":query, "context":context})
        return self._answer(self._answer_model, formatted_prompt)


    def _answer(self, llm: StructuredLLM, prompt: str)->GeneratedAnswer:
        try:
            result=llm.invoke(prompt)
            parsed=self._as_answer(result)
        except Exception as e:
            parsed=None
        
        if parsed is None:
            return GeneratedAnswer(answer="", abstained=True)
        if not parsed.answer.strip():
            return GeneratedAnswer(answer="", abstained=True)

        return parsed


    def _as_answer(self, result: str)->GeneratedAnswer | None:
        if isinstance(result, GeneratedAnswer):
            return result
        elif isinstance(result, dict):
            return GeneratedAnswer.model_validate(result)
        return None