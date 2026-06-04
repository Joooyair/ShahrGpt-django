import requests
import json
import uuid

from ai.config import embeddingUrl, qdrantUrl

def getEmbedding(text)-> list[float]:
    """"embeds text and returns embeded text as a vector"""
    embed_body = {
        "model": "embeddinggemma",
        "prompt": text
    }

    response = requests.post(
            url=f"{embeddingUrl}/api/embeddings",
            json=embed_body
        )
    response_json = response.json()
    try:
        vector = response_json['embedding']
        
    except:
        print(response_json)
        return
    
    return vector

def insertDataPointsFromFile(collection_name, FilePath):
    """Insert data points with embeddings"""

    # Load dataset
    with open(FilePath, 'r', encoding='utf-8') as file:
            data = json.load(file)

    point_count = 0
    points_list = []
    for item in data:
        text = f"""
        Topic: {item['topic']}
        Question: {item['question']}
        Answer: {item['answer']}
        Keywords: {", ".join(item['keywords'])}
        """
        vector = getEmbedding(text)

        points_list.append({
            "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, item['id'])),
            "vector": vector,
            "payload": {
                "id": item["id"],
                "topic": item["topic"],
                "question": item["question"],
                "answer": item["answer"],
                "keywords": item["keywords"]
            }
        })
        point_count += 1

    points = {
            "points": points_list
        }
    resp = requests.put(f"{qdrantUrl}/collections/{collection_name}/points", json=points)
    if resp.status_code == 200:
        print(f"inserted {point_count} points")
        return point_count

    print("smth went wrong")
    print("resp status code: ", resp.status_code)
    print(resp.content.decode())

def checkHealth():
    """Checks Qdrant health"""
    health = requests.get(f"{qdrantUrl}/collections")
    print("Health:", health.status_code, health.text, '\n')

def createCollection(collection_name):
    # Check Qdrant health
    checkHealth()

    # Check if collection exists
    resp = requests.get(f"{qdrantUrl}/collections/{collection_name}")
    if resp.status_code == 404:
        body = {
            "vectors": {
                "size": 768,
                "distance": "Cosine"
            }
        }
        create = requests.put(f"{qdrantUrl}/collections/{collection_name}", json=body)
        if create.status_code == 200:
            print("Created collection:",create.text)
            return
        print("didnt create collection ", create.status_code)
        return
    
    print("Collection already exists")