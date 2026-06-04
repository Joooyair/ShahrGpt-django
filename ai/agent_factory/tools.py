import requests
from ai.RAG.rag_services import similaritySearch
from ai.embedding import embedding_services
from config import gooya_base_url, gooya_api_base_url
from ai.agent_factory.param_types import PropertySearchRequestParams, ContextNameParams, RetrievedContext

def search_properties(request_params: PropertySearchRequestParams) -> dict:
    """
    Primary tool for property inquiries. Use this whenever the user expresses 
    any interest in finding, viewing, or searching for specific real estate listings, 
    apartments, or houses. This is the main tool for your task.
    """
    searching_url = gooya_api_base_url + 'api/search/properties/'
    print(searching_url)
    # Remove None values
    query_params = request_params.model_dump(exclude_none=True)
    response = requests.get(searching_url, params=query_params)
    response.raise_for_status()
    results = response.json()['results']
    for result in results:
        result['url'] = gooya_base_url+ f"properties/{result['slug']}"
    return results

def retrieve_context(userInput: str, context_name: ContextNameParams) -> RetrievedContext:
    """
    Secondary tool. ONLY use this if the user asks a general question about 
    the rules, laws, or company information that is NOT related to 
    finding a specific property. Do not use this to search for listings.
    Do NOT call this tool repeatedly.
    After receiving the result, you MUST produce the final answer.
    """
    print('called retrieve_context')
    embeddedInput = embedding_services.getEmbedding(userInput)
    result = similaritySearch(
        collection_name=context_name.collection_name,
        vector=embeddedInput,
        limit=2
    )
    if not result:
        return "No relevant FAQ context found."

    return "\n".join(result)