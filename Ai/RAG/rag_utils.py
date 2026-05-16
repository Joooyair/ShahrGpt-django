from Ai.RAG.services import getEmbedding, similaritySearch

def fetch_related_context(userInput:str) -> list[dict[str, str]]:
    embeddedInput = getEmbedding(userInput)
    result = similaritySearch(vector= embeddedInput, limit= 2)
    return result