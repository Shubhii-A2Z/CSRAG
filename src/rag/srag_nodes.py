

from rag import DecisionGateway, GenerationGateway, GraphState
class SRAGNodes:
    """SRAG nodes: retrieval gate, generate answers, support, usefulness and re-writing query"""

    def __init__(
        self,
        decisions: DecisionGateway,
        generation: GenerationGateway
    ):
        self._decisions=decisions
        self._generation=generation


    def decision_retrieval(self, state: GraphState)->GraphState:
        """SRAG retrieval gate: whether query needs documents"""

        query=self._find_rewritten_query(state)
        result=self._decisions.decide_retrieval(query)
        return state.model_copy(
            update={
                "needs_retrieval": result.needs_retrieval
            }
        )


    def direct_generate(self, state: GraphState)->GraphState:
        """SRAG direct generate: answer the query without any retrieval"""

        query=self._find_rewritten_query(query)
        response=self._generation.generate_direct_answer(query)
        return state.model_copy(
            update={
                "answer": response.answer
            }
        )


    def _find_rewritten_query(self, state: GraphState)->str:
        """Prefer a re-written query over the original one"""

        rewritten=(state.rewritten_query or "").strip()
        if rewritten:
            return rewritten
        return state.query.strip()