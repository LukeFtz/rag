from flask import Flask
from routes.routes import blueprints
import os

app = Flask(__name__, template_folder="templates")
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
app.register_blueprint(blueprints)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000,load_dotenv=True, debug=True)


# import requests
# import json


# response = requests.post(
#   url="<OPENROUTER_API_KEY>",
#   headers={
#     "Authorization": "Bearer <API_KEY>",
#     "HTTP-Referer": "http://localhost:3000", # Optional. Site URL for rankings on openrouter.ai.
#     "X-OpenRouter-Title": "Luke Fitzpatrick", # Optional. Site title for rankings on openrouter.ai.
#   },
#   data=json.dumps({
#     "model": "stealth/union-alpha",
#     "messages": [
#       {
#         "role": "user",
#         "content": "How to make a beer?"
#       }
#     ],
#     "temperature":0.3,
#     "max_tokens": 1000,
#   })
# )

# print(response.json())