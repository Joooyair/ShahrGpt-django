from Ai.agents.RAG.services import createCollection, insertDataPointsFromFile
dataPath = r"Ai\RAG\Data.Json"

if __name__ == "__main__":
    createCollection()
    insertDataPointsFromFile(dataPath)