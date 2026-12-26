from schemas import SUPPORT_LABEL


_MAX_QUESTIONS=400 # Batch size of Gemini / OpenAI Decision API calls
_RETRIEVAL_THRESHOLD=0.5 # SRAG retrieval gate: probability needed to retrieve
_REFUSED_CHUNK_PROBABILITY=0.5 # CRAG grade-chunks: refused chunks would be marked ambiguous
_SUPPORT_LABELS=tuple(SUPPORT_LABEL) # SRAG support check: possible labels
_SUPPORT_CHOICES=[ # SRAG support check: Decision API choices
    {
        "value": "supported",
        "description": "Every claim in the generated answer is grounded in the provided context"
    },
    {
        "value": "partial",
        "description": "Only some claims in the generated answer are grounded in the provided context"
    },
    {
        "value": "hallucinated",
        "description": "No claim in the generated answer is grounded in the provided context"
    }
]


def _openai_predicate_probability(answer: object)->float | None:
    """Extract predicate probability from OpenAI Decision API answer object"""

    # Check if answer contains type property
    if answer is None or getattr(answer, "type", None)!="predicate":
        return None
    
    # Check if answer contains probability property
    probability=getattr(answer, "probability", None)
    if probability is None:
        return None

    return float(probability)


def _gemini_predicate_probability(answer: object, name: str)->float | None:
    """Extract predicate probability from Gemini Decision API answer object"""

    # Check if answer contains predicate/noul name
    if answer is None or getattr(answer, name, None) is None:
        return None
    
    predicate_answer=getattr(answer, name, None)
    probability=getattr(predicate_answer, "noul", None)

    if probability is None:
        return None
    
    return float(probability)
