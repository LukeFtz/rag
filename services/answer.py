from conf.config import CONFIG
from langchain_openrouter import ChatOpenRouter
from langchain_classic.chains import RetrievalQAWithSourcesChain

class AIAnswer():
    def __init__(self, vector_store):
        self.vector_store=vector_store
        self.nlp_model=ChatOpenRouter(**CONFIG['openrouter'])
        self.prompt_config=CONFIG["propmt_config"]
        self.template_text=CONFIG["template_config"]
        self.top_k=CONFIG["similarity"]["topK"]

    def generate_nlp_response(self, input):
        pass

    def answer_question(self, question):
        chain = RetrievalQAWithSourcesChain.from_chain_type(
            retriever=self.generate_nlp_response
        )

        result = chain.invoke(question)
