import requests
import json

response = requests.post(
  url="<OPENROUTER_API_KEY>",
  headers={
    "Authorization": "Bearer <API_KEY>",
    "HTTP-Referer": "http://localhost:3000", # Optional. Site URL for rankings on openrouter.ai.
    "X-OpenRouter-Title": "Luke Fitzpatrick", # Optional. Site title for rankings on openrouter.ai.
  },
  data=json.dumps({
    "model": "stealth/union-alpha",
    "messages": [
      {
        "role": "user",
        "content": "How to make a beer?"
      }
    ],
    "temperature":0.3,
    "max_tokens": 1000,
  })
)

print(response.json())