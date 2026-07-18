from dataclasses import dataclass

import httpx

from ai.config import qdrantUrl


@dataclass(frozen=True)
class FaqHit:
    score: float
    answer: str
    question: str = ""
    keywords: tuple[str, ...] = ()


def _hits_from_results(results: list) -> list[FaqHit]:
    hits: list[FaqHit] = []

    for item in results:
        payload = item.get("payload", {}) or {}
        answer = payload.get("answer")
        if not answer:
            continue
        keywords = payload.get("keywords") or []
        if not isinstance(keywords, list):
            keywords = []
        hits.append(
            FaqHit(
                score=float(item.get("score") or 0.0),
                answer=str(answer).strip(),
                question=str(payload.get("question") or "").strip(),
                keywords=tuple(str(k).strip() for k in keywords if k),
            )
        )

    return hits


async def similarity_search(
    collection_name: str,
    vector: list[float],
    limit: int,
    client: httpx.AsyncClient,
) -> list[FaqHit]:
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

    return _hits_from_results(resp.json()["result"])
