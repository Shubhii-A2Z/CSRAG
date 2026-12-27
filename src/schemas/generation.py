from pydantic import BaseModel, ConfigDict


class GeneratedAnswer(BaseModel):
    """schema to store grounded answers from LLM"""

    model_config=ConfigDict(extra="ignore")

    answer: str
    abstained: bool