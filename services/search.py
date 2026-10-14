from conf.config import CONFIG
from services.answer import AIAnswer
    

class SearchProcessor:
    def __init__(self, site_url:str=""):
        self.ai_chat = AIAnswer()

    def create_and_store_embeddings(self, sources:str, thread:str):
        feedback = self.ai_chat.ingest_data(sources,thread)

        print("✔ Data Loaded to database")
        return " ".join(feedback)

    def get_answers(self, question:str, thread:str):
        """Get answers from the database with AI."""
        answer = self.ai_chat.answer_question(question,thread)
        return answer
