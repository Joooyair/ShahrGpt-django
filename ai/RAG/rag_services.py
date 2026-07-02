import httpx

from ai.config import qdrantUrl


def _contexts_from_results(results: list) -> list[str]:
    contexts = []

    for item in results:
        payload = item.get("payload", {})
        answer = payload.get("answer")

        if answer:
            contexts.append(f"Answer: {answer}")

    return contexts


async def similarity_search(
    collection_name: str,
    vector: list[float],
    limit: int,
    client: httpx.AsyncClient,
) -> list[str]:
    body = {
        "vector": vector,
        "limit": limit,
        "with_payload": True,
        "with_vector": False,
    }

    resp = await client.post(
        f"{qdrantUrl}/collections/{collection_name}/points/search",
        json=body,
    )

    if resp.status_code != 200:
        print("Search failed:", resp.text)
        return []

    return _contexts_from_results(resp.json()["result"])
