from typing import override, Sequence, Any
from rag import DecisionClient


class OpenAIDecisionClient(DecisionClient):


    @override
    def create(
        self,
        *,
        input: str,
        model: str,
        questions: Sequence[dict[str, Any]]
    )->Any:
        pass


    @override
    def ask(
        self,
        evidence_input: str,
        questions: Sequence[dict[str, Any]]
    )->dict[str, Any]:
        pass