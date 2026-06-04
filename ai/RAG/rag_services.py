import requests

from ai.config import embeddingUrl, qdrantUrl


def similaritySearch(collection_name, vector: list[float], limit: int):

    body = {
        "vector": vector,
        "limit": limit,
        "with_payload": True,
        "with_vector": False
    }

    resp = requests.post(
        f"{qdrantUrl}/collections/{collection_name}/points/search",
        json=body
    )

    if resp.status_code != 200:
        print("Search failed:", resp.text)
        return []

    results = resp.json()["result"]

    contexts = []

    for item in results:
        payload = item.get("payload", {})

        answer = payload.get("answer")

        if answer:
            contexts.append(
                f"Answer: {answer}"
            )

    return contexts