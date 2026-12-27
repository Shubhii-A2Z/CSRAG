from typing import Literal
from rag import GraphState


RetrievalRoute=Literal["fetch_candidates", "direct_generate"]
GradeRoute=Literal["refine_context", "expand_with_web"]
SupportRoute=Literal["check_usefulness", "rewrite_query_and_retry"]
RewriteRoute=Literal["fetch_candidates", "check_usefulness"]
UsefulnessRoute=Literal["end", "expand_with_web"]


def _hit_loop_cap(state: GraphState)->bool:
    """Return True if the maximum number of loops has been reached, to avoid infinite loops"""

    return state.loop_count >= state.max_loops


def route_after_retrieval(state: GraphState)->RetrievalRoute:
    """
    Decide whether to fetch candidates or generate directly using parametric memory
    """

    if state.needs_retrieval is False:
        return RetrievalRoute["direct_generate"]
    return RetrievalRoute["fetch_candidates"]


def route_after_grade(state: GraphState)->GradeRoute:
    """
    Decide whether to refine context or expand with web search
    """

    if state.verdict=="correct":
        return GradeRoute["refine_context"]
    return GradeRoute["expand_with_web"]


def route_after_support(state: GraphState)->SupportRoute:
    """
    Decide whether to check usefulness or rewrite query and retry
    """

    if state.support=="supported" or _hit_loop_cap(state):
        return SupportRoute["check_usefulness"]
    return SupportRoute["rewrite_query_and_retry"]


def route_after_rewrite(state: GraphState)->RewriteRoute:
    """
    Decide whether to check usefulness or fetch candidates (chunks) for rewritten query
    """

    if _hit_loop_cap(state) or check_rewrite_is_duplicate(state):
        return RewriteRoute["check_usefulness"]
    return RewriteRoute["fetch_candidates"]


def route_after_usefulness(state: GraphState)->UsefulnessRoute:
    """
    Decide whether to end or expand with web search
    """

    if state.usefulness_sufficient or _hit_loop_cap(state):
        return UsefulnessRoute["end"]
    return UsefulnessRoute["expand_with_web"]


def check_rewrite_is_duplicate(state: GraphState)->bool:
    """
    Check if the rewritten query is a duplicate of any seen query
    """

    rewritten_query=_normalize(state.rewritten_query)
    if not rewritten_query:
        return True
    
    seen={_normalize(query) for query in state.seen_queries}
    seen.add(_normalize(state.query))

    return rewritten_query in seen


def _normalize(query: str)->str:
    """
    Normalize a query by removing extra whitespace and converting to lowercase
    """

    if query is None:
        return ""
    
    return " ".join(query.strip().split()).casefold()