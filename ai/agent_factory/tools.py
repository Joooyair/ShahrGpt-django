import requests
from ai.RAG.rag_services import similaritySearch
from ai.embedding import embedding_services
from ai.config import gooya_base_url, gooya_api_base_url
from ai.agent_factory.param_types import (
    PropertySearchRequestParams,
    ContextNameParams,
    PropertySearchResponseParams,
    RetrievedContext)

def search_properties(request_params: PropertySearchRequestParams) -> list[PropertySearchResponseParams]:
    """
    Primary tool for property inquiries. Use this whenever the user expresses 
    any interest in finding, viewing, or searching for specific real estate listings, 
    apartments, or houses. This is the main tool for your task.
    IMPORTANT:
    - Call this tool ONLY ONCE per user request.
    - Do NOT call the tool again with the same parameters.
    - After recieving the result of this tool, you must fill in the response field "follow_up_question" yourself
    """
    searching_url = gooya_api_base_url + 'api/search/properties/'
    print(searching_url)
    # Remove None values
    query_params = request_params.model_dump(exclude_none=True)
    response = requests.get(searching_url, params=query_params)
    response.raise_for_status()

    api_results = response.json()["results"]

    properties = []

    for r in api_results:

        property_item = PropertySearchResponseParams(
            title = r["title"],
            image_url= r['images'][0]['image'], # 'images': [{'id': 3264, 'image': 'https://c748821.parspack.net/c748821/....'
            price=str(r["price"]),
            measure=float(r["measure"]),
            rooms=r["rooms"],
            floor=None,
            location=r["location"],
            facilities="پارکینگ، انباری، آسانسور",
            agent=r["agent"]["full_name"] if r["agent"] else None,
            agent_phonenumber=r["agent"]["phone"] if r["agent"] else None,
            summary=r["title"],
            property_url=gooya_base_url + f"properties/{r['slug']}",
        )

        properties.append(property_item)

    return properties

def retrieve_context(userInput: str, context_name: ContextNameParams) -> RetrievedContext:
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
    print('called retrieve_context')
    embeddedInput = embedding_services.getEmbedding(userInput)
    results = similaritySearch(
        collection_name=context_name.collection_name,
        vector=embeddedInput,
        limit=4
    )
    if not results:
        return "No relevant FAQ context found."
    
    print(results)
    return RetrievedContext(contexts=results)
