import os
import re
import sys
import asyncio
import aiohttp
import logging
import traceback
from urllib.parse import urlparse

from langchain_huggingface import HuggingFaceEmbeddings
from conf.database import VectorStore
from conf.config import CONFIG
from langgraph.graph import MessagesState
from langchain_core.messages import SystemMessage
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langsmith.wrappers import wrap_openai
from openai import OpenAI

# module logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

import operator
from typing import Annotated

from bs4 import BeautifulSoup

class State(MessagesState):
    top_results: str


def add_or_reset(current: list, update: list | None) -> list:
    if update is None:
        return []
    return (current or []) + update


class StatePopulate(MessagesState):
    sources: list[SystemMessage]
    document_list: list
    error_list: list[SystemMessage]
    added_list: list[SystemMessage]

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
    content = state["messages"][-1].content
    chain_question = content if isinstance(content, str) else content[0].get("text", "") if isinstance(content[0], dict) else content[0]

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

###### Source Graph ######
PLAYWRIGHT_SCRIPT = os.path.join(os.path.dirname(__file__), "playwright_fetch.py")

async def _playwright_fetch(url):
    result = await asyncio.create_subprocess_exec(
        sys.executable, PLAYWRIGHT_SCRIPT, url,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await result.communicate()
    if result.returncode != 0:
        raise RuntimeError(stderr.decode())
    return stdout.decode()


def get_sources(state: StatePopulate):
    sources = state["messages"][-1].content
    _sources = sources if isinstance(sources, str) else sources[0].get("text", "") if isinstance(sources[0], dict) else sources[0]
    chain_sources = re.split(r'[;,\n\t\s]+',_sources)
    return {"sources": [SystemMessage(content=chain_sources)]}

async def load_and_split(state: StatePopulate):
    pages_list = state["sources"][-1].content

    document_list=[]
    error_list=[]

    async with aiohttp.ClientSession(headers={"User-Agent": "Mozilla/5.0"}) as session:
        for page in pages_list:
            # basic URL validation
            parsed = urlparse(page if isinstance(page, str) else "")
            if not parsed.scheme or parsed.scheme not in ("http", "https"):
                msg = f"Invalid URL or missing scheme: {page}"
                logger.error(msg)
                error_list.append(page)
                continue

            try:
                async with session.get(page, timeout=aiohttp.ClientTimeout(total=120)) as resp:
                    if resp.status >= 400:
                        err_info = {"url": page, "status": resp.status, "reason": getattr(resp, 'reason', None)}
                        logger.error("HTTP error fetching %s: %s", page, err_info)
                        error_list.append(page)
                        continue
                    content = await resp.read()
            except Exception as e:
                logger.exception("Exception fetching %s: %s", page, e)
                error_list.append(page)
                continue

            soup = BeautifulSoup(content, "html.parser")
            body_text = soup.get_text(strip=True)
            is_spa = len(body_text) < 200 or soup.find(id="root") or soup.find(id="app")

            if is_spa:
                logger.warning("Is SPA, using playwright")
                try:
                    html = await _playwright_fetch(page)
                    soup = BeautifulSoup(html, "html.parser")
                except Exception as e:
                    tb = traceback.format_exc()
                    logger.exception("Playwright fetch failed for %s: %s", page, e)
                    error_list.append(page)
                    continue
            else:
                print("Is static page")

            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            document = soup.get_text(separator="\n", strip=True)

            try:
                text_splitter = RecursiveCharacterTextSplitter(**CONFIG['text_splitter'])
                text_list = text_splitter.split_text(document)
            except Exception as e:
                tb = traceback.format_exc()
                logger.exception("Text splitting failed for %s: %s", page, e)
                error_list.append(page)
                continue

            page_text_list = list(map(lambda x: {"page_content": x, 'metadata': {'source': page}}, text_list))
            document_list.append(page_text_list)

    if len(error_list) > 0 and len(document_list) > 0:
        return {
            "document_list": [{"role": "system", "content": document_list}],
            "error_list": [SystemMessage(content=error_list)]
        }
    elif len(document_list) > 0:
        return {"document_list": [{"role": "system", "content": document_list}]}

    return {
        "document_list": [],
        "error_list": [SystemMessage(content=error_list)]
    }
    

def create_and_store_embeddings(state: StatePopulate):
    document_list = state["document_list"][-1]["content"]
    logger.warning(f'★---⁑⁑ Error List: {state.get("error_list")}')

    error_list=[]
    added_list=[]

    _vector_storage = VectorStoreDB()
    for _document in document_list:
        try:
            for _doc in _document:
                _vector_storage.add_document(_doc)
            added_list.append(_document[0]['metadata']['source'])
        except Exception as e:
            logger.error(f'Error: {e}')
            error_list.append(_document[0]['metadata']['source'])
            continue

    if len(added_list)>0: print("✔ Data Loaded to database")

    logger.warning(f'★ Added List: {added_list}')
    logger.warning(f'⁑⁑ Error List: {error_list}')

    if len(error_list)>0 and len(added_list)>0:
        return {
            "added_list": [SystemMessage(content=added_list)],
            "error_list": [SystemMessage(content=error_list)]
        }
    if len(added_list)>0:
        return {
            "added_list": [SystemMessage(content=added_list)]
        }
    
    if len(error_list)>0:
        return {
            "error_list": [SystemMessage(content=error_list)]
        }
    return


def success_nlp_message(state: StatePopulate):
    added_list = state["added_list"][-1].content
    logger.warning(f'★⁑⁑ Error List: {state.get("error_list")}')

    prompt_config=CONFIG["propmt_content_saved_config"]
    template_text=CONFIG["template_content_saved_config"]

    nlp_model=wrap_openai(OpenAI(
        api_key=CONFIG['openrouter']['api_key'],
        base_url="https://openrouter.ai/api/v1"
    ))

    prompt =  template_text.format(
        role= prompt_config["role"],
        task= prompt_config["task"],
        tone= prompt_config["constraints"]["tone"],
        language=prompt_config["constraints"]["language"],
        format=prompt_config["constraints"]["format"],
        expected_structure=prompt_config["examples"],
        instructions='\n'.join(f'{i+1}, {ins}' for i, ins in enumerate(prompt_config["instructions"])),
        status='SUCCESS',
        sources=added_list
    )

    try:
        response = nlp_model.chat.completions.create(
            model=CONFIG['openrouter']['model'],
            messages=[{"role": "user", "content": prompt}]
        )
        raw_response = response.choices[0].message.content
        logger.warning(f'★ Raw response:  {raw_response}')
        return {"messages": [{"role": "assistant", "content": raw_response}]}
    except Exception as e:
        logger.error(e)
        return {"messages": [{"role": "assistant", "content": "Sorry, I wasn't able to create a response, but no problem the data was already saved"}]}


def failed_nlp_message(state: StatePopulate):
    error_list = state["error_list"][-1].content

    prompt_config=CONFIG["propmt_content_saved_config"]
    template_text=CONFIG["template_content_saved_config"]

    logger.warning(f'⁑⁑⁑⁑ Error List: {error_list}')

    nlp_model=wrap_openai(OpenAI(
        api_key=CONFIG['openrouter']['api_key'],
        base_url="https://openrouter.ai/api/v1"
    ))

    prompt =  template_text.format(
        role= prompt_config["role"],
        task= prompt_config["task"],
        tone= prompt_config["constraints"]["tone"],
        language=prompt_config["constraints"]["language"],
        format=prompt_config["constraints"]["format"],
        expected_structure=prompt_config["examples"],
        instructions='\n'.join(f'{i+1}, {ins}' for i, ins in enumerate(prompt_config["instructions"])),
        status='FAILED',
        sources=error_list
    )

    try:
        response = nlp_model.chat.completions.create(
            model=CONFIG['openrouter']['model'],
            messages=[{"role": "user", "content": prompt}]
        )
        raw_response = response.choices[0].message.content
        logger.warning(f'★ Raw response:  {raw_response}')
        return {"messages": [{"role": "assistant", "content": raw_response}]}
    except Exception as e:
        logger.error(e)
        return {"messages": [{"role": "assistant", "content": f"Sorry, I wasn't able to create a response, but theses sources faild: {error_list}"}]}
