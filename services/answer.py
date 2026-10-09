from langgraph.graph import MessagesState
from langgraph.checkpoint.memory import MemorySaver
from services.graph import build_graph
from langsmith import traceable


class State(MessagesState):
    top_results: str

class AIAnswer():
    def __init__(self):
        self.graph = build_graph(checkpointer=MemorySaver())

    @traceable(name="answer_question")
    def answer_question(self, question:str,thread:str):
        answer = self.graph.invoke(
            {"messages": [{"role": "user", "content": question}]},
            config={"configurable": {"thread_id": thread}}
        )

        print("✔ Answer successfully retrieved")
        return answer["messages"][-1].content
