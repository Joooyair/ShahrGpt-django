import requests
from rag_uils import getEmbedding, similaritySearch

baseUrl = "http://127.0.0.1:11434"
systemPromptPath = r'embedding\Data.Json'
with open(systemPromptPath, 'r', encoding='utf-8') as file:
    systemPrompt = file.read()        
 
userInput = 'what are containers'
embedInput = getEmbedding(userInput)
result = similaritySearch(vector= embedInput, limit= 2)

print(result)

body = {
    "model": "gemma3:4b",
    "stream": False,
    "messages": [
        {
            "role": "system",
            "content": systemPrompt + "\nCONTEXT:\n" + str(result)
        },
        {
            "role": "user",
            "content": userInput
        }
    ]
}

resp = requests.post(f"{baseUrl}/api/chat", json=body)
print(resp.status_code)

data = resp.json()
print(data["message"]["content"])
