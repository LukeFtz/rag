from conf.config import CONFIG
from langchain_openrouter import ChatOpenRouter
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

class AIAnswer():
    def __init__(self, vector_store):
        self.vector_store=vector_store
        self.nlp_model=ChatOpenRouter(**CONFIG['openrouter'])
        self.prompt_config=CONFIG["propmt_config"]
        self.template_text=CONFIG["template_config"]
        self.top_k=CONFIG["similarity"]["topK"]

        self.context={}

    def _retrive_vector_search_results(self):
        results = self.vector_store.vector_store.similarity_search_with_score(
            self.context["question"], k=CONFIG['similarity']['topK']
        )

        if len(results)==0:
            print("❌ '0' vector results Found")
            return {
                "question": self.context["question"],
                "error": "Sorry, I didn't find enough information to answer your question.",
            }

        top_score = results[0][1]
        print(f"✔ Found {len(results)}, Top score {round(top_score,3)}, results for question: '{self.context["question"]}'")
        _context = "\n\n--\n\n".join([doc.page_content for doc, score in results if score>0.5])

        self.context.update({
            "context":_context,
            "top_score":top_score
        })

        # Just for print
        return {"success":True}
        

    def _generate_nlp_response(self):
        response_prompt = ChatPromptTemplate.from_template(
            self.template_text
        )

        response_chain = response_prompt.pipe(self.nlp_model).pipe(StrOutputParser()) 

        if self.context is None:
            raise ValueError("No context found. Call retrive_vector_search_results() first.")

        print(f"🏴 Contex: {self.context}")
        try:
            raw_response = response_chain.invoke({
                "role":self.prompt_config["role"],
                "task":self.prompt_config["task"],
                "tone":self.prompt_config["constraints"]["tone"],
                "language":self.prompt_config["constraints"]["language"],
                "format":self.prompt_config["constraints"]["format"],
                "instructions":[
                    '\n'.join(f'{_idx+1}, {instruction}' for _idx,instruction in enumerate(self.prompt_config["instructions"]))
                ],
                "question":self.context["question"],
                "context":self.context["context"]
            })
        except Exception as e:
            return {
                    "question": self.context["question"],
                    "error": "Sorry, I wasn't able to answer your question.",
                }

        if raw_response.strip()=="": return {
                    "question": self.context["question"],
                    "error": "Sorry, I wasn't able to answer your question, try other question.",
                }
                
        print(f'★ Raw response:  {raw_response}')

        self.context["answer"]=raw_response
        return {"success":True}


    def answer_question(self, question):
        self.context.update({"question":question})

        answer_vector = self._retrive_vector_search_results()
        if answer_vector.get("error"): return f"{answer_vector.get("error")}"

        answer = self._generate_nlp_response()

        if answer.get("error"): return f"{answer.get("error")}"
        print("✔ Answer successfully retrieved")
        return self.context["answer"]
