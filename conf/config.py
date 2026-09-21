import os
from dotenv import load_dotenv

load_dotenv()

CONFIG = {
    "neo4j":{
        "url":os.getenv("NEO4J_HOST"),
        "username":os.getenv("NEO4J_USERNAME"),
        "password":os.getenv("NEO4J_PASSWORD"),
        "index_name":'precious_plastic',
        "search_type":'vector',
        "text_node_properties":'text',
        "node_label":'Chunk',
    },
    "openrouter": {
        "nlp_model": os.getenv("NLP_MODEL"),
        "url": os.getenv("OPENROUTER_API"),
        "api_key": os.getenv("OPENROUTER_KEY"),
        "temperature": 0.3,
        "max_retries": 2,
        "default_headers": {
            "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL"),
            "X-Title": os.getenv("OPENROUTER_SITE_NAME"),
        }
    },
    "text_splitter":{
        "chunk_size": 500,
        "chunk_overlap": 50
    },
    "embedding": {
        "model": os.getenv("EMBEDDING_MODEL"),
        "pre_trained_options":{
            "ftype":"fp32"
        },
        "dimensions": 384
    },
    "similarity":{
        "topK": 3
    }
}