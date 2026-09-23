import os
from dotenv import load_dotenv

load_dotenv()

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
        "chunk_size": 500,
        "chunk_overlap": 50
    },
    "embedding": {
        "model_name": os.getenv("EMBEDDING_MODEL"),
        "encode_kwargs":{
            "normalize_embeddings": True,
        }
    },
    "similarity":{
        "topK": 3
    },
    "propmt_config":{
            "metadata": {
                "created_by": "Precius Plastic",
                "date": "2026-09-23",
                "version": "1.0",
                "category": "recycle",
                "tags": ["recycle", "build", "machine", "plastic"]
            },
            "task": "Answering questions about recycle plastics and build plastics recycle machine for sustainability purposes.",
            "role": "You are an assistant specializing in build plastics recycle machine and recycling plastics.",
            "instructions": [
                "Use ONLY the information from the provided context to answer.",
                "If the context does not contain sufficient information, state that you did not find the information.",
                "Be clear and concise, and use examples when appropriate.",
                "Maintain an educational and friendly tone.",
                "If there is code or examples in the context, include them in the response.",
                "Respond in Portuguese in a natural, conversational way.",
                "Structure your response in paragraphs when necessary.",
                "Use analogies and practical examples to facilitate understanding."
            ],
            "constraints": {
                "language": "pt-BR",
                "tone": "educational and friendly",
                "max_length": 500,
                "format": "natural text with examples"
            },
            "examples": [
                {
                "question": "How to build a Shredder machine?",
                "expected_structure": "Clear definition followed by a practical example"
                }
            ],
            "context_rules": {
                "use_only_provided_context": True,
                "cite_examples_from_context": True,
                "indicate_if_insufficient_context": True
            }
    },
    "template_config":'''
You are a {role}.
**Context and Rules:**
- Task: {task}
- Tone of voice: {tone}
- Language: {language}
- Response format: {format}

**Important instructions:**
{instructions}

**User question:**
{question}

**Context retrieved from the document:**
{context}

**Response:**
Provide a clear, educational response in Portuguese. Use examples from the context whenever available.
'''
}