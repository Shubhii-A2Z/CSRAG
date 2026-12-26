from rag import DecisionClient, _MAX_QUESTIONS
from typing import Sequence, Any


class DecisionGateway:
    """CRAG and SRAG gateway backed by OpenAI and Gemini Decisions API"""

    def __init__(
        self,
        *,
        client: DecisionClient,
        model: str,
        grade_upper_threshold: float,
        grade_lower_threshold: float,
        sentence_keep_threshold: float,
        utility_threshold: float
    ):
        self._client=client
        self._model=model
        self._grade_upper_threshold=grade_upper_threshold
        self._grade_lower_threshold=grade_lower_threshold
        self._sentence_keep_threshold=sentence_keep_threshold
        self._utility_threshold=utility_threshold


    def _ask(
        self,
        evidence_input: str,
        questions: Sequence[dict[str, Any]]
    )->dict[str, Any]:

        return self._client.ask(
            evidence_input=evidence_input,
            questions=questions
        )