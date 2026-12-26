from schemas import UtilityDecision
from rag import DecisionClient, _MAX_QUESTIONS, _gemini_predicate_probability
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


    def check_usefulness(
        self,
        query: str,
        answer: str
    )->UtilityDecision:
        """SRAG Usefulness Check: decides whether the answer fully addresses the query or not"""

        answers=self._ask(
            evidence_input=f"Query: {query}\n\nAnswer: {answer}",
            questions={
                "utility": {
                    "type": "noul",
                    "instructions": "Does this answer fully address the query"
                }
            }
        )

        probability=_gemini_predicate_probability(answers.get("utility"))
        
        # if probability is None, it means the model refused to answer the question and by default it is not useful
        # if probability is >= self._utility_threshold, it means the answer meets threshold value, hence useful
        # else it is not useful
        return UtilityDecision(
            sufficient=False if probability is None else probability>=self._utility_threshold,
            probability=probability,
            refused=True if probability is None else False
        )


    def _ask(
        self,
        evidence_input: str,
        questions: Sequence[dict[str, Any]]
    )->dict[str, Any]:

        return self._client.ask(
            evidence_input=evidence_input,
            questions=questions
        )