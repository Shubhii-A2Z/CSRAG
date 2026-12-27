from pydantic import BaseModel, ConfigDict, Field


class GeneratedAnswer(BaseModel):
    """schema to store grounded answers from LLM"""

    model_config=ConfigDict(extra="ignore")

    answer: str
    abstained: bool


class QueryRewrite(BaseModel):
    """schema to store query re-writing"""

    model_config=ConfigDict(extra="ignore")

    unsupported_claims: list[str]=Field(default_factory=list)
    rewritten_query:str
    sub_queries: list[str]