from langchain_huggingface import HuggingFaceEmbeddings
from conf.database import VectorStore
from conf.config import CONFIG
from langgraph.graph import MessagesState

from langsmith.wrappers import wrap_openai
from openai import OpenAI

class State(MessagesState):
    top_results: str

class VectorStoreDB():
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(**CONFIG['embedding'])
        self.vector_store= VectorStore(self.embeddings)

    def retrieve_vectors(self, chain_question:str):
        return self.vector_store.vector_store.similarity_search_with_score(
            chain_question, k=CONFIG['similarity']['topK']
        )

    def add_document(self, document):
        self.vector_store.add_document(document)

def retrive_vector_search_results(state: State):
    chain_question = state["messages"][-1].content

    _vector_storage = VectorStoreDB()

    results = _vector_storage.retrieve_vectors(chain_question)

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

def generate_nlp_response(state: State):
    chain_question = state["messages"][-1].content

    prompt_config=CONFIG["propmt_config"]
    template_text=CONFIG["template_config"]

    nlp_model=wrap_openai(OpenAI(
        api_key=CONFIG['openrouter']['api_key'],
        base_url="https://openrouter.ai/api/v1"
    ))

    _context = state.get("top_results" or None)
    print(f"🏴 Generating NLP response for question: '{_context}'")

    prompt =  template_text.format(
        role= prompt_config["role"],
        task= prompt_config["task"],
        tone= prompt_config["constraints"]["tone"],
        language=prompt_config["constraints"]["language"],
        format=prompt_config["constraints"]["format"],
        instructions='\n'.join(f'{i+1}, {ins}' for i, ins in enumerate(prompt_config["instructions"])),
        question=chain_question,
        context=_context
    )

    if _context is None:
        raise ValueError("No context found. Call retrive_vector_search_results() first.")

    print(f"🏴 Contex: {_context}")
    try:
        response = nlp_model.chat.completions.create(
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

    return {"messages": [{"role": "assistant", "content": raw_response}]}