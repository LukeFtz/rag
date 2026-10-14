import os
from dotenv import load_dotenv
from pathlib import Path
import json

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
_ANSWER_PATH=BASE_DIR/'answer.json'
_TEMPLATE_PATH=BASE_DIR/'template.txt'
_CONTENT_SAVED_PATH=BASE_DIR/'content_saved.json'
_TEMPLATE_CONTENT_SAVED_PATH=BASE_DIR/'template_content_saved.txt'

CONFIG = {
    "neo4j":{
        "url":os.getenv("NEO4J_HOST"),
        "username":os.getenv("NEO4J_USER"),
        "password":os.getenv("NEO4J_PASSWORD"),
        "index_name":'precious_plastic',
        "search_type":'vector',
        "text_node_properties":['text'],
        "node_label":'Chunk',
        "embedding_node_property": 'embedding'
    },
    "openrouter": {
        "model": os.getenv("NLP_MODEL"),
        "api_key": os.getenv("OPENROUTER_KEY"),
        "temperature": 0.3,
        "max_tokens":1024,
        "max_retries": 2,
        "default_headers": {
            "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL"),
            "X-Title": os.getenv("OPENROUTER_SITE_NAME"),
        }
    },
    "text_splitter":{
        "chunk_size": 1000,
        "chunk_overlap": 200
    },
    "embedding": {
        "model_name": os.getenv("EMBEDDING_MODEL"),
        "encode_kwargs":{
            "normalize_embeddings": True,
        }
    },
    "similarity":{
        "topK": 10
    },
    "propmt_config":json.loads(open(_ANSWER_PATH,encoding='utf-8').read()),
    "template_config":open(_TEMPLATE_PATH,encoding='utf-8').read(),
    "propmt_content_saved_config":json.loads(open(_CONTENT_SAVED_PATH,encoding='utf-8').read()),
    "template_content_saved_config":open(_TEMPLATE_CONTENT_SAVED_PATH,encoding='utf-8').read()
}