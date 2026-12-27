from typing import Literal
from pydantic import BaseModel, ConfigDict


VERDICT=Literal["correct", "incorrect", "ambiguous"]
SUPPORT_LABEL=Literal["supported", "partial", "hallucinated"]


class RetrievalDecision(BaseModel):
    """CSRAG retrieval gate result: whether the query needs documents or not."""

    model_config=ConfigDict(frozen=True)

    needs_retrieval: bool
    probability: float | None
    refused: bool


class ChunkGrade(BaseModel):
    """CRAG grade the chunks for one retrieved set of documents"""

    model_config=ConfigDict(frozen=True)

    probability: float | None
    refused: bool
    index: int


class GradeResult(BaseModel):
    """CRAG grade chunk result: per-chunk score and the final verdict"""

    model_config=ConfigDict(frozen=True)

    grades: list[ChunkGrade]
    max_probability: float | None
    verdict: VERDICT


class SentenceDecision(BaseModel):
    """CRAG step whether one sentence strip, after scoring, should be kept or not, and drop the ones with low scores"""

    model_config=ConfigDict(frozen=True)

    keep: bool
    refused: bool
    index: int
    probability: float | None


class SupportDecision(BaseModel):
    """SRAG if generated answer is supported by retrieved facts"""

    model_config=ConfigDict(frozen=True)

    label: SUPPORT_LABEL
    confidence: float | None
    refused: bool


class UtilityDecision(BaseModel):
    """SRAG usefullness-check: whether the answer fully addresses the query or not"""

    model_config=ConfigDict(frozen=True)

    sufficient: bool
    probability: float | None
    refused: bool
