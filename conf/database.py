from dotenv import load_dotenv
from langchain_neo4j import Neo4jVector
from conf.config import CONFIG
from langchain_core.documents import Document


class VectorStore():
    def __init__(self, embeddings):
        self.vector_store = Neo4jVector.from_existing_graph(
            embedding=embeddings,
            **CONFIG['neo4j']
        )

    def add_document(self, document):
        doc = Document(**document)
        self.vector_store.add_documents([doc])

    def close_store(self):
        self.vector_store.close()
