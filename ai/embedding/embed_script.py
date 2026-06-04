from ai.embedding.embedding_services import createCollection, insertDataPointsFromFile
import os

baseFilePath = os.path.join("ai", "embedding")

if __name__ == "__main__":
    collection_name = input('enter collection name:\n')
    fileName = input('enter File name:\n')
    filePath = os.path.join(baseFilePath, fileName)

    createCollection(collection_name)
    insertDataPointsFromFile(collection_name=collection_name ,FilePath= filePath)