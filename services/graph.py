from langgraph.graph import StateGraph, START, END
from services.deeps import State,retrive_vector_search_results,generate_nlp_response


def build_graph(checkpointer=None):
    graph = StateGraph(State)
    graph.add_node("retrive_vector_search_results", retrive_vector_search_results)
    graph.add_node("generate_nlp_response", generate_nlp_response)

    graph.add_edge(START, "retrive_vector_search_results")
    graph.add_edge("retrive_vector_search_results", "generate_nlp_response")
    graph.add_edge("generate_nlp_response", END)

    return graph.compile(checkpointer=checkpointer)

graph = build_graph()