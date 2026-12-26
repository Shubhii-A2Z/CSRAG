from schemas import SUPPORT_LABEL, ChunkGrade, VERDICT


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


def _gemini_predicate_probability(answer: object)->float | None:
    """Extract predicate probability from Gemini Decision API answer object"""

    # Check if answer contains noul (predicate) attribute
    probability=getattr(answer, "noul", None)

    if probability is None:
        return None
    
    return float(probability)


def _chunk_grade(index: int, answer: object, type: str)->ChunkGrade:
    """CRAG: grade the chunks based on predicate probability from Decision API, whether chunks contains enough facts to answer user query (YES/NO predicate)"""

    probability=_openai_predicate_probability(answer) if type=="openai" else _gemini_predicate_probability(answer)

    # CRAG: refused if the predicate probability is not available
    if probability is None:
        return ChunkGrade(
            index=index,
            refused=True,
            probability=None,
        )

    return ChunkGrade(
        probability=probability,
        refused=False,
        index=index
    )


def _gemini_choice_label(answer: object)->SUPPORT_LABEL | None:
    """SRAG: extract supported/partial/hallucinated choice from Gemini Decision API, whether the answer is supported by retrieved facts"""

    # Check if answer contains choice attribute
    choice=getattr(answer, "choice", None)

    # choice should be exactly one of defined support label
    if choice in _SUPPORT_LABELS:
        return choice

    return None


def _openai_choice_label(answer: object)->SUPPORT_LABEL | None:
    """SRAG: extract supported/partial/hallucinated choice from OpenAI Decision API, whether the answer is supported by retrieved facts"""

    # Check if answer contains choice attribute
    if answer is None or getattr(answer, "type", None)!="choice":
        return None

    choice=getattr(answer, "choice", None)

    # choice should be exactly one of defined support label
    if choice in _SUPPORT_LABELS:
        return choice

    return None


def _verdict(max_probability: float | None, *, upper_threshold: float, lower_threshold: float)->VERDICT:
    """CRAG: determine whether the chunks correctly answer user query"""

    if max_probability is None:
        return VERDICT["ambiguous"]
    
    # case1: If atleast one chunk has probability >= upper_threshold
    if max_probability >= upper_threshold:
        return VERDICT["correct"]

    # Case2: If all chunks have probability < lower_threshold
    if max_probability < lower_threshold:
        return VERDICT["incorrect"]
    
    # Case3: Otherwise
    return VERDICT["ambiguous"]