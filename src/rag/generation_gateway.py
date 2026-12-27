from configs import Settings
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from rag import StructuredLLM
from schemas import GeneratedAnswer, QueryRewrite


_GROUNDED_PROMPT="""
Answer the query using only the provided context.
If the context is missing the facts needed to answer, set abstained to True and keep the answer short.
Do not use outside knowledge.

Query:
{query}

Context:
{context}
"""

_DIRECT_PROMPT="""
Answer the query directly.
If you cannot answer it, keep abstained to True and keep the answer short.

Query:
{query}
"""

_REWRITE_PROMPT="""
The previous answer was not fully supported.
List the unsupported claims, rewrite the query so retrieval can find the missing facts, and focused subqueries when useful.
If nothing needs re-writing, return the original query.

Query:
{query}

Answer:
{answer}

Context:
{context}
"""


class GenerationGateway:
    """CSRAG generation related methods: grounded answers, direct answers and claim focused rewrites"""

    def __init__(self, settings: Settings):
        self._answer_model=ChatOpenAI(
            model=settings.answer_model,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url
        ).with_structured_output(GeneratedAnswer)

        self._rewrite_model=ChatOpenAI(
            model=settings.rewrite_model,
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url
        ).with_structured_output(QueryRewrite)


    def generate_grounded_answer(self, query: str, context: str)->GeneratedAnswer:
        """Generate grounded answer for the query using the provided context.
        
        Args:
            query: The query to answer.
            context: The context to use for answering the query.
        Returns:
            GeneratedAnswer: The grounded answer.
        """

        prompt=ChatPromptTemplate(messages=_GROUNDED_PROMPT)
        formatted_prompt=prompt.format({"query":query, "context":context})
        return self._answer(self._answer_model, formatted_prompt)


    def generate_direct_answer(self, query: str)->GeneratedAnswer:
        """Generate direct answer for the query using llm parametric memory"""

        prompt=ChatPromptTemplate(messages=_DIRECT_PROMPT)
        formatted_prompt=prompt.format({"query":query})
        return self._answer(self._answer_model, formatted_prompt)
    

    def rewrite_query(self, query: str, answer: str, context: str)->QueryRewrite:
        """Rewriting the query"""

        prompt=ChatPromptTemplate(messages=_REWRITE_PROMPT)
        formatted_prompt=prompt.format({"query":query,"answer":answer,"context":context})

        try:
            result=self._rewrite_model.invoke(prompt)
            parsed=self._as_rewrite(result)
        except Exception:
            parsed=None
        
        if parsed is None or not parsed.rewritten_query.strip():
            return QueryRewrite(unsupported_claims=[], new_query=query, subqueries=[])
        return parsed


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


    def _as_rewrite(self, result: str)->QueryRewrite | None:
        if isinstance(result, QueryRewrite):
            return result
        elif isinstance(result, dict):
            return QueryRewrite.model_validate(result)
        return None