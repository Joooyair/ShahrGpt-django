"""
Router tools. They fetch data and store it on AgentDeps; they do not write
the final user-facing message (that happens in agent_service after we stop).
"""

from pydantic_ai import RunContext
from time import monotonic

from ai.RAG.rag_services import FaqHit, similarity_search
from ai.embedding import embedding_services
from ai.config import gooya_base_url, gooya_api_base_url
from ai.agent_factory.agent_logging import (
    log_faq_hits,
    log_property_search_params,
    log_property_search_result,
    log_property_search_timing,
    log_retrieve_context,
    log_retrieve_context_timing,
)
from ai.agent_factory.deps import AgentDeps, ToolRunRecord
from ai.agent_factory.location_resolve import resolve_location_id
from ai.agent_factory.param_types import (
    PropertySearchRequestParams,
    ContextNameParams,
    PropertySearchResponseParams,
    PropertySearchSummary,
    RetrievedContext,
)
from ai.agent_factory.utils import (
    format_facilities,
    format_floor,
    format_price_value,
)


def _faq_contexts_from_hits(hits: list[FaqHit]) -> list[str]:
    """Format hits so the light FAQ model can see both question and answer."""
    blocks = []
    for hit in hits:
        question = hit.question or "(unknown question)"
        blocks.append(f"Q: {question}\nA: {hit.answer}")
    return blocks


def _store_faq_contexts(
    deps: AgentDeps,
    hits: list[FaqHit],
    user_input: str,
) -> list[str]:
    contexts = _faq_contexts_from_hits(hits)
    deps.faq_contexts = contexts
    log_faq_hits(user_input, hits)
    return contexts


async def load_faq_contexts(
    user_input: str,
    client,
    deps: AgentDeps,
    *,
    collection_name: str = "FAQ",
    limit: int = 3,
) -> list[str]:
    """Embed + search FAQ (Qdrant vector ranking as returned)."""
    started_at = monotonic()
    embed_started_at = monotonic()
    embedded_input = await embedding_services.get_embedding(user_input, client)
    embed_s = monotonic() - embed_started_at

    hits: list[FaqHit] = []
    search_s = None
    if embedded_input is not None:
        search_started_at = monotonic()
        hits = await similarity_search(
            collection_name=collection_name,
            vector=embedded_input,
            limit=limit,
            client=client,
        )
        search_s = monotonic() - search_started_at

    log_retrieve_context(user_input, collection_name, len(hits))
    log_retrieve_context_timing(
        embed_s=embed_s,
        search_s=search_s,
        total_s=monotonic() - started_at,
    )
    if not hits:
        return []

    return _store_faq_contexts(deps, hits, user_input)


def _first_image_url(images) -> str:
    if not isinstance(images, list) or not images:
        return ""
    first = images[0]
    if isinstance(first, dict):
        return first.get("image") or ""
    return ""


async def search_properties(
    ctx: RunContext[AgentDeps],
    request_params: PropertySearchRequestParams,
) -> PropertySearchSummary:
    """Search Gooya listings for buy/rent/sale interest (vague asks OK)."""
    started_at = monotonic()
    searching_url = gooya_api_base_url + "api/search/properties/"
    query_params = request_params.model_dump(exclude_none=True)

    location_id, city_id = resolve_location_id(
        query_params.pop("location", None), query_params.get("city")
    )
    if location_id is not None:
        query_params["location"] = location_id
    if city_id is not None:
        query_params["city"] = city_id

    if query_params.get("transaction_type") == "rent":
        if "max_price" in query_params and "max_rent" not in query_params:
            query_params["max_rent"] = query_params.pop("max_price")
        elif "max_price" in query_params:
            query_params.pop("max_price", None)
        if "min_price" in query_params and "min_rent" not in query_params:
            query_params["min_rent"] = query_params.pop("min_price")
        elif "min_price" in query_params:
            query_params.pop("min_price", None)

    log_property_search_params(query_params)
    tool_args = dict(query_params)

    response = await ctx.deps.http_client.get(searching_url, params=query_params)
    response.raise_for_status()

    api_results = response.json()["results"]
    properties = []

    for r in api_results:
        property_item = PropertySearchResponseParams(
            title=r["title"],
            image_url=_first_image_url(r.get("images")),
            price=format_price_value(r.get("price")),
            mortgage=format_price_value(r.get("mortgage")),
            rent=format_price_value(r.get("rent")),
            measure=float(r["measure"]),
            rooms=r["rooms"],
            floor=format_floor(r.get("floor")),
            location=r["location"],
            facilities=format_facilities(r),
            agent=r["agent"]["full_name"] if r["agent"] else None,
            agent_phonenumber=r["agent"]["phone"] if r["agent"] else None,
            summary=r["title"],
            property_url=gooya_base_url + f"properties/{r['slug']}",
        )
        properties.append(property_item)

    ctx.deps.search_was_called = True
    ctx.deps.properties = properties

    summary = PropertySearchSummary(
        count=len(properties),
        titles=[p.title for p in properties],
    )
    duration_s = monotonic() - started_at
    ctx.deps.tool_runs.append(
        ToolRunRecord(
            tool_name="search_properties",
            arguments=tool_args,
            result=summary.model_dump(),
            duration_seconds=duration_s,
        )
    )
    log_property_search_result(summary.count, summary.titles)
    log_property_search_timing(duration_s)
    return summary


async def retrieve_context(
    ctx: RunContext[AgentDeps],
    userInput: str,
    context_name: ContextNameParams,
) -> RetrievedContext:
    """FAQ / Gooya info for non-listing questions (not for finding properties)."""
    started_at = monotonic()
    tool_args = {
        "userInput": userInput,
        "collection_name": context_name.collection_name,
    }
    contexts = await load_faq_contexts(
        userInput,
        ctx.deps.http_client,
        ctx.deps,
        collection_name=context_name.collection_name,
    )
    duration_s = monotonic() - started_at
    # String (not RetrievedContext): deps.faq_contexts stays empty, so the
    # service does not early-exit; the router writes a NormalResponse instead.
    if not contexts:
        ctx.deps.tool_runs.append(
            ToolRunRecord(
                tool_name="retrieve_context",
                arguments=tool_args,
                result={"hit_count": 0, "contexts": []},
                duration_seconds=duration_s,
            )
        )
        return "No relevant FAQ context found."

    retrieved = RetrievedContext(contexts=contexts)
    ctx.deps.tool_runs.append(
        ToolRunRecord(
            tool_name="retrieve_context",
            arguments=tool_args,
            result={
                "hit_count": len(contexts),
                "contexts": contexts,
            },
            duration_seconds=duration_s,
        )
    )
    return retrieved
