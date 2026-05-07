import json
import requests
import time
dataPath = "C:/Users/LENOVO/Desktop/PythonMyG/Sherkat/DjangoShahrGpt/embedding/Data.Json"
embeddingUrl = "http://127.0.0.1:11434" # local ollama models api url??
qdrantUrl = "http://localhost:6333"

def similaritySearch(vector: list[float], limit: int):

    body = {
        "vector": vector,
        "limit": limit,
        "with_payload": True,
        "with_vector": False
    }

    resp = requests.post(
        f"{qdrantUrl}/collections/gooya/points/search",
        json=body
    )

    if resp.status_code != 200:
        print("Search failed:", resp.text)
        return []

    resp_json = resp.json()

    results = resp_json["result"]

    texts = []

    for item in results:
        if "payload" in item and "text" in item["payload"]:
            texts.append(item["payload"]["text"])

    return texts
    

def getEmbedding(text):

    embed_body = {
        "model": "embeddinggemma",
        "prompt": text
    }

    response = requests.post(
        url=f"{embeddingUrl}/api/embeddings",
        json=embed_body
    )
    response_json = response.json()
    # print(response_json, "\n\n")
    embeddings = response_json['embedding']
    # print(f'embedding {embeddings}')
    return embeddings

def insertDataPointsFromFile(dataPath):
    """Insert data points with embeddings"""

    # Load dataset
    with open(dataPath, 'r', encoding='utf-8') as file:
            data = json.load(file)

    point_count = 0
    for idx, item in enumerate(data):
        text = f"Topic: {item['topic']}. Description: {item['descriptions']}"
        embeddings = getEmbedding(text)

        points = {
            "points": [
                {
                    "id": idx,
                    "vector": embeddings,
                    "payload": {
                        "text": item,
                        "timestamp": time.time()
                    }
                }
            ]
        }
        resp = requests.put(f"{qdrantUrl}/collections/gooya/points", json=points)
        if resp.status_code == 200:
            point_count += 1

    print(f"inserted {point_count} points")
    return point_count

def checkHealth():
    """Checks Qdrant health"""
    health = requests.get(f"{qdrantUrl}/collections")
    print("Health:", health.status_code, health.text, '\n')

def createCollection():
    # Check Qdrant health
    checkHealth()

    # Check if collection exists
    resp = requests.get(f"{qdrantUrl}/collections/gooya")
    # print("Collection check:", resp.status_code, resp.text)

    if resp.status_code == 404:
        body = {
            "vectors": {
                "size": 768,
                "distance": "Cosine"
            }
        }
        create = requests.put(f"{qdrantUrl}/collections/gooya", json=body)
        if create.status_code == 200:
            print("Created collection:",create.text)
            return
        print("didnt create collection ", create.status_code)
        return
    print("Collection already exists")



if __name__ == "__main__":
    createCollection()
    insertDataPointsFromFile(dataPath)
# print(text)
