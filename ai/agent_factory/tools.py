from pydantic_ai import RunContext
from time import monotonic

from ai.RAG.rag_services import FaqHit, similarity_search
from ai.RAG.faq_rank import (
    lexical_score,
    pick_best_faq_hit,
    should_use_faq_answer,
)
from ai.embedding import embedding_services
from ai.config import (
    FAQ_DIRECT_ANSWER_MIN_LEXICAL,
    FAQ_DIRECT_ANSWER_MIN_SCORE,
    gooya_base_url,
    gooya_api_base_url,
)
from ai.agent_factory.agent_logging import (
    log_faq_hits,
    log_faq_short_circuit,
    log_property_search_params,
    log_property_search_result,
    log_property_search_timing,
    log_retrieve_context,
    log_retrieve_context_timing,
)
from ai.agent_factory.deps import AgentDeps
from ai.agent_factory.param_types import (
    PropertySearchRequestParams,
    ContextNameParams,
    PropertySearchResponseParams,
    PropertySearchSummary,
    RetrievedContext,
)

_FACILITY_FIELDS = {
    "has_parking": "پارکینگ",
    "has_storage": "انباری",
    "has_elevator": "آسانسور",
    "has_balcony": "بالکن",
    "has_pool": "استخر",
    "has_jacuzzi": "جکوزی",
    "has_sauna": "سونا",
    "has_security": "نگهبانی",
    "has_janitor": "سرایداری",
    "has_conference_hall": "سالن کنفرانس",
    "has_gas": "گاز",
    "has_electricity": "برق",
    "has_water": "آب",
    "has_phone": "تلفن",
    "has_wastewater": "فاضلاب",
    "has_license": "پروانه ساخت",
    "double_glazed_windows": "پنجره دوجداره",
    "sound_insulation": "عایق صدا",
    "has_well": "چاه",
}

_RETRIEVE_CONTEXT_CACHE_TTL_SECONDS = 300
_RETRIEVE_CONTEXT_CACHE_MAX_ENTRIES = 256
_retrieve_context_cache: dict[tuple[str, str], tuple[float, list[FaqHit]]] = {}


def _normalize_context_query(text: str) -> str:
    return " ".join(text.strip().split()).lower()


def _cache_get(collection_name: str, user_input: str) -> list[FaqHit] | None:
    key = (collection_name, _normalize_context_query(user_input))
    cached = _retrieve_context_cache.get(key)
    if cached is None:
        return None

    expires_at, hits = cached
    if expires_at <= monotonic():
        _retrieve_context_cache.pop(key, None)
        return None
    return hits


def _cache_set(collection_name: str, user_input: str, hits: list[FaqHit]) -> None:
    if len(_retrieve_context_cache) >= _RETRIEVE_CONTEXT_CACHE_MAX_ENTRIES:
        _retrieve_context_cache.pop(next(iter(_retrieve_context_cache)))
    key = (collection_name, _normalize_context_query(user_input))
    _retrieve_context_cache[key] = (monotonic() + _RETRIEVE_CONTEXT_CACHE_TTL_SECONDS, hits)


def _apply_faq_direct_answer(
    deps: AgentDeps,
    hits: list[FaqHit],
    user_input: str,
) -> list[str]:
    """Pick the best FAQ hit and use its answer when the match is good enough."""
    contexts = [f"Answer: {hit.answer}" for hit in hits]
    deps.faq_contexts = contexts
    log_faq_hits(user_input, hits)

    best = pick_best_faq_hit(user_input, hits)
    if best is None:
        return contexts

    lex = lexical_score(user_input, best)
    # FAQ answers are already curated — prefer them over a slow second LLM.
    # Use best hit whenever lexical match is decent OR vector score is strong.
    # Also accept the clear winner when it beats other hits on lexical score.
    other_lex = [
        lexical_score(user_input, h) for h in hits if h is not best
    ]
    is_clear_winner = lex >= 0.5 and (not other_lex or lex > max(other_lex))

    if is_clear_winner or should_use_faq_answer(
        user_input,
        best,
        min_vector_score=FAQ_DIRECT_ANSWER_MIN_SCORE,
        min_lexical_score=FAQ_DIRECT_ANSWER_MIN_LEXICAL,
    ):
        deps.faq_direct_answer = best.answer
        deps.faq_direct_score = best.score
        log_faq_short_circuit(
            best.score,
            best.answer,
            FAQ_DIRECT_ANSWER_MIN_SCORE,
            lexical=lex,
            min_lexical=FAQ_DIRECT_ANSWER_MIN_LEXICAL,
            question=best.question,
        )
    return contexts


def _format_facilities(property_data: dict) -> str | None:
    facilities = [
        label
        for field, label in _FACILITY_FIELDS.items()
        if property_data.get(field)
    ]
    return "، ".join(facilities) if facilities else None



def _format_floor(value) -> str | None:
    if value is None:
        return None
    return str(value)


def _format_price_value(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        if int(value) == 0:
            return None
    except (TypeError, ValueError):
        pass
    return str(value)


async def search_properties(
    ctx: RunContext[AgentDeps],
    request_params: PropertySearchRequestParams,
) -> PropertySearchSummary:
    """
    Primary tool for property inquiries. Use this whenever the user expresses
    any interest in finding, viewing, or searching for specific real estate listings,
    apartments, or houses. This is the main tool for your task.
    IMPORTANT:
    - Call this tool ONLY ONCE per user request.
    - Do NOT call the tool again with the same parameters.
    - After this tool returns, the system sends listings to the user automatically;
      you do not need to invent listing details.
    - For rent: budget → min_rent/max_rent and/or min_mortgage/max_mortgage.
      Never use min_price/max_price for rentals.
    - For sale: budget → min_price/max_price.
    """
    started_at = monotonic()
    searching_url = gooya_api_base_url + "api/search/properties/"
    query_params = request_params.model_dump(exclude_none=True)

    # Guard: models often put rental budgets in max_price; fix before calling the API.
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

    response = await ctx.deps.http_client.get(searching_url, params=query_params)
    response.raise_for_status()

    api_results = response.json()["results"]
    properties = []

    for r in api_results:
        property_item = PropertySearchResponseParams(
            title=r["title"],
            image_url=r["images"][0]["image"],
            price=_format_price_value(r.get("price")),
            mortgage=_format_price_value(r.get("mortgage")),
            rent=_format_price_value(r.get("rent")),
            measure=float(r["measure"]),
            rooms=r["rooms"],
            floor=_format_floor(r.get("floor")),
            location=r["location"],
            facilities=_format_facilities(r),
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
    log_property_search_result(summary.count, summary.titles)
    log_property_search_timing(monotonic() - started_at)
    return summary


async def retrieve_context(
    ctx: RunContext[AgentDeps],
    userInput: str,
    context_name: ContextNameParams,
) -> RetrievedContext:
    """
    Secondary tool. ONLY use this if the user asks a general question about
    the rules, laws, or company information that is NOT related to
    finding a specific property. Do not use this to search for listings.
    Do NOT call this tool repeatedly.
    After receiving the result, you MUST produce the final answer.

    Rules:
    - Call this tool at most once.
    - The returned text already contains all relevant context.
    - After receiving the result, answer the user directly.
    - Never call this tool again for the same question.
    """
    started_at = monotonic()
    cached_hits = _cache_get(context_name.collection_name, userInput)
    if cached_hits is not None:
        hit_count = len(cached_hits)
        log_retrieve_context(userInput, context_name.collection_name, hit_count)
        log_retrieve_context_timing(
            embed_s=None,
            search_s=None,
            total_s=monotonic() - started_at,
            cache_hit=True,
        )
        contexts = _apply_faq_direct_answer(ctx.deps, cached_hits, userInput)
        return RetrievedContext(contexts=contexts)

    embed_started_at = monotonic()
    embedded_input = await embedding_services.get_embedding(userInput, ctx.deps.http_client)
    embed_s = monotonic() - embed_started_at

    hits: list[FaqHit] = []
    search_s = None
    if embedded_input is not None:
        search_started_at = monotonic()
        hits = await similarity_search(
            collection_name=context_name.collection_name,
            vector=embedded_input,
            limit=3,
            client=ctx.deps.http_client,
        )
        search_s = monotonic() - search_started_at

    hit_count = len(hits)
    log_retrieve_context(userInput, context_name.collection_name, hit_count)
    log_retrieve_context_timing(
        embed_s=embed_s,
        search_s=search_s,
        total_s=monotonic() - started_at,
        cache_hit=False,
    )
    if not hits:
        return "No relevant FAQ context found."

    _cache_set(context_name.collection_name, userInput, hits)
    contexts = _apply_faq_direct_answer(ctx.deps, hits, userInput)
    return RetrievedContext(contexts=contexts)
