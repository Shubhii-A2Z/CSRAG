from typing import Sequence, Any

class DecisionClient:

    def create(
        self,
        *,
        input: str,
        model: str,
        questions: Sequence[dict[str, Any]]
    )->Any: ...


    def ask(
        self,
        evidence_input: str,
        questions: Sequence[dict[str, Any]]
    )->dict[str, Any]: ...