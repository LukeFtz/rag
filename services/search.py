import os
import re
import sys
import subprocess
import requests
from bs4 import BeautifulSoup
from conf.config import CONFIG
from conf.database import VectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings


PLAYWRIGHT_SCRIPT = os.path.join(os.path.dirname(__file__), "playwright_fetch.py")


def _playwright_fetch(url):
    result = subprocess.run(
        [sys.executable, PLAYWRIGHT_SCRIPT, url],
        capture_output=True, text=True, timeout=130
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout
    

class SearchProcessor:
    def __init__(self, site_url:str=""):
        self._site_url=site_url
        self._text_splitter_config = CONFIG['text_splitter']
        self.embeddings = HuggingFaceEmbeddings(**CONFIG['embedding'])
        self.vector_store= VectorStore(self.embeddings)
        self.document_list=[]

    def load_and_split(self):
        """Fetch the document from a URL."""
        resp=None
        try:
            # try Remix .data endpoint first
            data_url = self._site_url.rstrip('/') + '.data'
            resp = requests.get(data_url, headers={"Accept": "application/json"}, timeout=120)
        except Exception:
            print(f"Is not .data page")

        try:
            if resp and resp.status_code == 200 and 'application/json' in resp.headers.get('content-type', ''):
                print(f"Is .data page!")
                document = re.sub(r'[\{\}\[\]"_:\d,]+', ' ', resp.text)
            else:
                # check if static or React SPA
                resp = requests.get(self._site_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
                body_text = soup.get_text(strip=True)
                is_spa = len(body_text) < 200 or soup.find(id="root") or soup.find(id="app")

                if is_spa:
                    print("Is SPA, using playwright")
                    html = _playwright_fetch(self._site_url)
                    soup = BeautifulSoup(html, "html.parser")
                else:
                    print("Is static page")

                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()
                document = soup.get_text(separator="\n", strip=True)
        except Exception as e:
            return f"Fetch failed: {e}"

        text_splitter = RecursiveCharacterTextSplitter(**self._text_splitter_config)
        text_list = text_splitter.split_text(document)

        self.document_list=list(map(lambda x: {"page_content":x, 'metadata': 
                                   {'source': self._site_url}
                                   }, text_list)
                                )

        # Return just for print
        return self.document_list

    def create_and_store_embeddings(self):
        for _document in self.document_list:
            self.vector_store.add_document(_document)

        print("✔ Data Loaded to database")

    def get_answers(self, question):
        """Get answers from the database."""

        results = self.vector_store.vector_store.similarity_search(
            question, k=CONFIG['similarity']['topK']
        )
        print(f"✔ Found {len(results)} results for question: '{question}'")
        print(f"🏴 Results: {results}")

        print("✔ Answer retrived")


    def set_url(self, site_url:str):
        self._site_url=site_url
