from conf.config import CONFIG

from langsmith.wrappers import wrap_openai
from openai import OpenAI

from langgraph.graph import StateGraph, MessagesState, START, END

class State(MessagesState):
    top_results: str

class AIAnswer():
    def __init__(self, vector_store):
        self.vector_store=vector_store
        self.nlp_model=wrap_openai(OpenAI(
            api_key=CONFIG['openrouter']['api_key'],
            base_url="https://openrouter.ai/api/v1"
        ))
        self.graph = StateGraph(State)

        self.prompt_config=CONFIG["propmt_config"]
        self.template_text=CONFIG["template_config"]
        self.top_k=CONFIG["similarity"]["topK"]

        self.configurate_graph_chain()

    def _retrive_vector_search_results(self, state: State):
        chain_question = state["messages"][-1].content
        results = self.vector_store.vector_store.similarity_search_with_score(
            chain_question, k=CONFIG['similarity']['topK']
        )

        if len(results)==0:
            print("❌ '0' vector results Found")
            return {
                "question": chain_question,
                "error": "Sorry, I didn't find enough information to answer your question.",
            }

        top_score = results[0][1]
        print(f"✔ Found {len(results)}, Top score {round(top_score,3)}, results for question: '{chain_question}'")
        _context = "\n\n--\n\n".join([doc.page_content for doc, score in results if score>0.5])

        # Just for print
        return {"top_results":_context or ""}
        
    def _generate_nlp_response(self,state: State):
        chain_question = state["messages"][-1].content

        _context = state.get("top_results" or None)
        print(f"🏴 Generating NLP response for question: '{_context}'")

        prompt = self.template_text.format(
            role=self.prompt_config["role"],
            task=self.prompt_config["task"],
            tone=self.prompt_config["constraints"]["tone"],
            language=self.prompt_config["constraints"]["language"],
            format=self.prompt_config["constraints"]["format"],
            instructions='\n'.join(f'{i+1}, {ins}' for i, ins in enumerate(self.prompt_config["instructions"])),
            question=chain_question,
            context=_context
        )

        if _context is None:
            raise ValueError("No context found. Call retrive_vector_search_results() first.")

        print(f"🏴 Contex: {_context}")
        try:
            response = self.nlp_model.chat.completions.create(
                model=CONFIG['openrouter']['model'],
                messages=[{"role": "user", "content": prompt}]
            )
            raw_response = response.choices[0].message.content
        except Exception as e:
            return {
                    "question": chain_question,
                    "error": "Sorry, I wasn't able to answer your question.",
                }

        if raw_response.strip()=="": return {
                    "question": chain_question,
                    "error": "Sorry, I wasn't able to answer your question, try other question.",
                }
                
        print(f'★ Raw response:  {raw_response}')

        return {"messages": [raw_response]}

    def configurate_graph_chain(self):
        self.graph.add_node("retrive_vector_search_results", self._retrive_vector_search_results)
        self.graph.add_node("generate_nlp_response", self._generate_nlp_response)

        self.graph.add_edge(START, "retrive_vector_search_results")
        self.graph.add_edge("retrive_vector_search_results", "generate_nlp_response")
        self.graph.add_edge("generate_nlp_response", END)

        self.graph = self.graph.compile()

    def answer_question(self, question):

        answer = self.graph.invoke({"messages": [{"role": "user", "content": question}]})

        print("✔ Answer successfully retrieved")
        return answer["messages"][-1].content
