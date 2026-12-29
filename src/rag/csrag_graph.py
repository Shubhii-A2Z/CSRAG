from langgraph.graph.state import CompiledStateGraph
from collections.abc import Callable
from rag import CRAGNodes, SRAGNodes, GraphState, route_after_retrieval, route_after_grade, route_after_support, route_after_rewrite, route_after_usefulness
from langgraph.graph import StateGraph, START, END

NodeFn=Callable[[GraphState], GraphState]

_MAX_LOOPS=3

class CSRAGGraph:

    def create_csrag_nodes(self, crag_nodes: CRAGNodes, srag_nodes: SRAGNodes)->dict[str, NodeFn]:
        """Create CSRAG Graph nodes"""

        return {
            "decision_retrieval": srag_nodes.decision_retrieval,
            "direct_generate": srag_nodes.direct_generate,
            "fetch_chunks": crag_nodes.fetch_chunks,
            "grade_chunk": crag_nodes.grade_chunk,
            "expand_with_web": crag_nodes.expand_with_web,
            "refine_context": crag_nodes.refine_context,
            "synthesize_answer": srag_nodes.synthesize_answer,
            "support_check": srag_nodes.support_check,
            "check_usefulness": srag_nodes.usefulness_check,
            "rewrite_and_retry": srag_nodes.rewrite_and_retry
        }


    def add_csrag_edges(self, graph: StateGraph)->None:
        """Add straight CSRAG Edges"""

        graph.add_edge(START, "decision_retrieval")
        graph.add_edge("fetch_candidates", "grade_chunk")
        graph.add_edge("expand_with_web", "refine_context")
        graph.add_edge("refine_context", "synthesize_answer")
        graph.add_edge("synthesize_answer", "support_check")
        graph.add_edge("direct_generate", "check_usefulness")


    def add_routing_edges(self, graph: StateGraph)->None:
        """Add CSRAG conditional edges using routing utility"""

        graph.add_conditional_edges(
            "decision_retrieval",
            route_after_retrieval,
            {
                "fetch_candidates": "fetch_candidates",
                "expand_with_web": "expand_with_web"
            }
        )

        graph.add_conditional_edges(
            "grade_chunk",
            route_after_grade,
            {
                "refine_context": "refine_context",
                "expand_with_web": "expand_with_web"
            }
        )

        graph.add_conditional_edges(
            "support_check",
            route_after_support,
            {
                "check_usefulness": "check_usefulness",
                "rewrite_and_retry": "rewrite_and_retry"
            }
        )

        graph.add_conditional_edges(
            "rewrite_and_retry",
            route_after_rewrite,
            {
                "fetch_candidates": "fetch_candidates",
                "check_usefulness": "check_usefulness"
            }
        )

        graph.add_conditional_edges(
            "check_usefulness",
            route_after_usefulness,
            {
                "end": END,
                "expand_with_web": "expand_with_web"
            }
        )


    def compile_csrag_graph(self, crag_nodes: CRAGNodes, srag_nodes: SRAGNodes)->CompiledStateGraph:
        """Build & Compile the hybrid CSRAG StateGraph"""

        graph=StateGraph(GraphState)
        for name, node in self.create_csrag_nodes(crag_nodes, srag_nodes):
            graph.add_node(name, node)

        self.add_csrag_edges(graph)
        self.add_routing_edges(graph)
        return graph.compile()


    def invoke_graph(self, graph: CompiledStateGraph, query: str)->GraphState:
        """Invoke the compiled CSRAG StateGraph"""
        result=graph.invoke({"query": query, "max_loops": _MAX_LOOPS})
        return GraphState.model_validate(result)