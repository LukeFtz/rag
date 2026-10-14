from langgraph.graph import StateGraph, START, END
from services.deeps import State, StatePopulate, retrive_vector_search_results,generate_nlp_response,\
                            get_sources,load_and_split,create_and_store_embeddings,success_nlp_message,failed_nlp_message


def build_graph(checkpointer=None):
    graph = StateGraph(State)
    graph.add_node("retrive_vector_search_results", retrive_vector_search_results)
    graph.add_node("generate_nlp_response", generate_nlp_response)

    graph.add_edge(START, "retrive_vector_search_results")
    graph.add_edge("retrive_vector_search_results", "generate_nlp_response")
    graph.add_edge("generate_nlp_response", END)

    return graph.compile(checkpointer=checkpointer)

graph = build_graph()


def build_ingestion_graph(checkpointer=None):
    ingestion = StateGraph(StatePopulate)
    ingestion.add_node("get_sources", get_sources)
    ingestion.add_node("load_and_split", load_and_split)
    ingestion.add_node("create_and_store_embeddings", create_and_store_embeddings)
    ingestion.add_node("success_nlp_message", success_nlp_message)
    ingestion.add_node("failed_nlp_message", failed_nlp_message)

    ingestion.add_edge(START, "get_sources")
    ingestion.add_edge("get_sources", "load_and_split")
    ingestion.add_conditional_edges(
            "load_and_split", 
            lambda state: "success" if len(state.get("document_list",[])) > 0 else "failed",
            {
                "success": "create_and_store_embeddings",
                "failed": "failed_nlp_message"
            }
    )
    ingestion.add_conditional_edges(
        "create_and_store_embeddings",
        lambda state: "success" if len(state.get("added_list",[])) > 0 else "failed",
        {
            "success": "success_nlp_message",
            "failed": "failed_nlp_message"
        }
    )
    ingestion.add_conditional_edges(
        "success_nlp_message",
        lambda state: "failed" if len(state.get("error_list",[])) > 0 else "ok",
        {
            "failed": "failed_nlp_message",
            "ok": END
        }
    )
    ingestion.add_edge("failed_nlp_message", END)

    return ingestion.compile(checkpointer=checkpointer)

ingestion = build_ingestion_graph()