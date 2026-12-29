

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
                "answer": response.answer,
                "abstained": response.abstained
            }
        )
    

    def synthesize_answer(self, state: GraphState)->GraphState:
        """SRAG synthesize answer: answer the query with the help of context"""

        query=self._find_rewritten_query(state)
        context=self._context_from_state(state)
        result=self._generation.generate_grounded_answer(query, context)

        return state.model_copy(
            update={
                "answer": result.answer,
                "abstained": result.abstained
            }
        )
    

    def support_check(self, state: GraphState)->GraphState:
        """SRAG support check: label whether the generated answer is supported by context"""

        query=self._find_rewritten_query(state)
        context=self._context_from_state(state)
        answer=state.answer

        result=self._decisions.check_support(query, answer, context)
        return state.model_copy(
            update={
                "support": result.label
            }
        )


    def usefulness_check(self, state: GraphState)->GraphState:
        """SRAG usefulness check: decide whether the answer fully addresses the query"""

        query=self._find_rewritten_query(state)
        answer=state.answer

        result=self._decisions.check_usefulness(query, answer)
        return state.model_copy(
            update={
                "usefulness_sufficient": result.sufficient
            }
        )


    def rewrite_and_retry(self, state: GraphState)->GraphState:
        """SRAG rewrite: rewrite the query and count the retry loop"""

        query=self._find_rewritten_query(state)
        answer=state.answer
        context=self._context_from_state(state)

        result=self._generation.rewrite_query(query, answer, context)

        seen_queries=state.seen_queries
        if query and query not in seen_queries:
            seen_queries.append(query)

        return state.model_copy(
            update={
                "rewritten_query": result.rewritten_query,
                "seen_queries": seen_queries,
                "loop_count": state.loop_count+1
            }
        )


    def _context_from_state(self, state: GraphState)->str:
        """Get context from either refined_context or documents"""

        # First checking if refined_context is present
        refined_context=(state.refined_context or "").strip()
        if refined_context:
            return refined_context
        
        # otherwise taking from the documents retrieved
        return "\n\n".join(
            document.content.strip()
            for document in state.documents
            if document.content.strip()
        )


    def _find_rewritten_query(self, state: GraphState)->str:
        """Prefer a re-written query over the original one"""

        rewritten=(state.rewritten_query or "").strip()
        if rewritten:
            return rewritten
        return state.query.strip()