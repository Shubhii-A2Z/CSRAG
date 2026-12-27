from google import genai
from configs import get_settings
from schemas import UtilityDecision, SupportDecision, RetrievalDecision, GradeResult, ChunkGrade, SentenceDecision
from rag import DecisionClient, _MAX_QUESTIONS, _gemini_predicate_probability, _SUPPORT_CHOICES, _gemini_choice_label, _RETRIEVAL_THRESHOLD, _chunk_grade, _REFUSED_CHUNK_PROBABILITY, _verdict
from typing import Sequence, Any


class DecisionGateway:
    """CRAG and SRAG decision gateway backed by OpenAI and Gemini Decisions API"""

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
    

    @classmethod
    def from_settings(cls)->DecisionGateway:
        """Create DecisionGateway from env variables"""

        settings=get_settings()
        return cls(
            client=genai.Client(api_key=settings.gemini_api_key, http_options={"api_version": "v1beta"}),
            model=settings.gemini_model,
            grade_upper_threshold=settings.grade_upper_threshold,
            grade_lower_threshold=settings.grade_lower_threshold,
            sentence_keep_threshold=settings.sentence_keep_threshold,
            utility_threshold=settings.utility_threshold
        )


    def decide_retrieval(
        self,
        query: str
    )->RetrievalDecision:
        """CSRAG retrieval decision: decide whether the query needs external documents"""

        answers=self._ask(
            evidence_input=query,
            questions={
                "needs_retrieval": {
                    "type": "noul",
                    "instructions": "Does this query needs external documents to answer?"
                }
            }
        )

        probability=_gemini_predicate_probability(answers.get("needs_retrieval"))

        # if probability is None, it means the model refused to answer the question and by default no retrieval is needed
        # if probability is >= _RETRIEVAL_THRESHOLD, it means the query needs external documents
        # else no retrieval is needed
        return RetrievalDecision(
            needs_retrieval=False if probability is None else probability>=_RETRIEVAL_THRESHOLD,
            probability=probability,
            refused=True if probability is None else False
        )


    def grade_chunks(
        self,
        query: str,
        chunks: Sequence[str]
    )->GradeResult:
        """CRAG Chunk Grading: grades each chunk based on its relevance to the query"""

        # create questions dictionary for each chunk
        questions={
            f"chunk_{index}": {
                "type": "noul",
                "instructions": (
                    "Does this chunk contains facts that answers the query?\n\n"
                    f"Chunk:\n{chunk}"
                )
            }
            for index, chunk in enumerate(chunks)
        }

        answers=self._ask(evidence_input=query, questions=questions)

        # create a list of chunk grades from the answers
        chunk_grades: list[ChunkGrade]=[
            _chunk_grade(index=index, answer=answers.get(f"chunk_{index}"))
            for index in range(len(chunks))
        ]
        
        # Getting the probability score of each chunk
        scores=[grade.probability if grade.probability is not None else _REFUSED_CHUNK_PROBABILITY for grade in chunk_grades]

        return GradeResult(
            grades=chunk_grades,
            max_probability=max(scores),
            verdict=_verdict(max_probability=max(scores), upper_threshold=self._grade_upper_threshold, lower_threshold=self._grade_lower_threshold)
        )


    def check_usefulness(
        self,
        query: str,
        answer: str
    )->UtilityDecision:
        """SRAG Usefulness Check: decides whether the answer fully addresses the query or not"""

        answers=self._ask(
            evidence_input=f"Query:\n{query}\n\nAnswer:\n{answer}",
            questions={
                "utility": {
                    "type": "noul",
                    "instructions": "Does this answer fully address the query?"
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


    def check_support(
        self,
        query: str,
        answer: str,
        context: str
    )->SupportDecision:
        """SRAG Support decision / Hallucination check: decides whether the answer is supported by context(chunks) or not"""

        answers=self._ask(
            evidence_input=f"Query:\n{query}\n\nAnswer:\n{answer}\n\nContext:\n{context}",
            questions={
                "support": {
                    "type": "choice",
                    "instructions": "How well is the answer supported by the context?",
                    "criteria": {
                        choices["value"]: choices["description"]
                        for choices in _SUPPORT_CHOICES
                    }
                }
            }
        )

        label=_gemini_choice_label(answers.get("support"))
        if label is None:
            return SupportDecision(label="partial", confidence=None, refused=True)
        
        confidence=getattr(answers.get("support"), "confidence", None)
        return SupportDecision(
            label=label,
            confidence=float(confidence) if confidence is not None else None,
            refused=False
        )


    def keep_strips(
        self,
        query: str,
        answer: str,
        strips: Sequence[str]
    )->list[SentenceDecision]:
        """CRAG Step: Decides after stripping the relevant correct chunks, to whether keep or drop them"""

        if not strips:
            return []
        
        questions={
            f"strip_{index}": {
                "type": "noul",
                "instruction": (
                    "Does this sentence strip contain facts that helps answering the query?"
                    f"Strip: {strip}"
                )
            }
            for index, strip in enumerate(strips)
        }

        answers=self._ask(
            evidence_input=f"Query:\n{query}\n\nAnswer:\n{answer}",
            questions=questions
        )

        decisions: list[SentenceDecision]=[]

        for index in len(strips):
            probability=_gemini_predicate_probability(answers.get(f"strip_{index}"))
            # Drop the strip if the model refuses to answer
            if probability is None:
                decisions.append(SentenceDecision(
                    keep=False,
                    refused=True,
                    index=index,
                    probability=None
                ))
            # If the model answers the question, then we decide whether to keep or drop the strip based on probability
            else:
                decisions.append(SentenceDecision(
                    keep=probability >= self._sentence_keep_threshold,
                    probability=probability,
                    index=index,
                    refused=False
                ))

        return decisions


    def _ask(
        self,
        evidence_input: str,
        questions: Sequence[dict[str, Any]]
    )->dict[str, Any]:

        return self._client.ask(
            evidence_input=evidence_input,
            questions=questions
        )