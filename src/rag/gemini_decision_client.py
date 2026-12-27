from configs import get_settings
from google import genai
from typing import override, Sequence, Any
from rag import DecisionClient, _MAX_QUESTIONS


class GeminiDecisionClient(DecisionClient):


    @override
    def create(
        self,
        *,
        input: str,
        model: str,
        questions: Sequence[dict[str, Any]]
    )->Any:
        self.settings=get_settings()
        self._client=genai.Client(
            api_key=self.settings.gemini_api_key,
            http_options={"api_version": "v1beta"}
        )


    @override
    def ask(
        self,
        evidence_input: str,
        questions: Sequence[dict[str, Any]]
    )->dict[str, Any]:

        answers_response: dict[str, Any]={}
        questions_list=list(questions)

        for start in range(0, len(questions_list), _MAX_QUESTIONS):
            batch=questions_list[start: start+_MAX_QUESTIONS]

            try:
                response=self._client.decisions.create(
                    model=self._model,
                    input=evidence_input,
                    questions=batch
                )
            except Exception:
                continue

            answers=getattr(response, "answers", None) or []
            for answer in answers:
                name=answer
                answers_response[str(name)]=answer
        
        return answers_response