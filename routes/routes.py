import os
import requests
from markdown_it import MarkdownIt
from flask import Blueprint, render_template, request, session
from dotenv import load_dotenv
from services.search import SearchProcessor
import uuid

load_dotenv()

blueprints = Blueprint("main", __name__)

API_URL = os.getenv("OPENROUTER_API")
API_KEY = os.getenv("OPENROUTER_KEY")
NLP_MODEL = os.getenv("NLP_MODEL")


def ask(query: str) -> str:
    res = requests.post(
        API_URL,
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={"model": NLP_MODEL, "messages": [{"role": "user", "content": query}]},
        timeout=30,
    )
    res.raise_for_status()
    data = res.json()
    return data["choices"][0]["message"]["content"]


def handlePost():
    query = request.form.get("query", "").strip()
    messages = session.get("messages", [])
    if "thread" not in session:
        session["thread"] = str(uuid.uuid4())
    thread_id = session["thread"]
    _search = SearchProcessor()
    try:
        if query.startswith('resources:'):
            resources = query.replace('resources:','').split(';')
            resp=""
            for _resources in resources:
                print(f'┤ resources: {_resources}')
                _search.set_url(_resources.strip())
                slipted_text = _search.load_and_split()
                _search.create_and_store_embeddings()
                print(f'text saved size: {len(slipted_text)}')
                resp+="\n * "+ _resources 
            response = f"resources: " + resp
        elif query.startswith('question:'):
            query = query.replace('question:', '')
            _answer=_search.get_answers(question=query.strip(),thread=thread_id)
            response = MarkdownIt().render(ask(_answer))
        else:
            response = 'Options are "resources:" or "question:"'

        messages.append({"role": "user", "content": query})
        messages.append({"role": "assistant", "content": response})
        session["messages"] = messages
        return render_template("index.html", messages=messages)
    except Exception as e:
        messages.append({"role": "user", "content": query})
        messages.append({"role": "assistant", "content": f"Error: {str(e)}", "error": True})
        session["messages"] = messages
        return render_template("index.html", messages=messages)


@blueprints.route("/clear", methods=["POST"])
def clear():
    session.pop("messages", None)
    return render_template("index.html", messages=[])


@blueprints.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        return handlePost()
    return render_template("index.html", messages=session.get("messages", []))
