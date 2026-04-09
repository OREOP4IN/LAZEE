"""Multi-Repo Codebase RAG Tool"""
import json
import chromadb
from tools.registry import registry

chroma_client = chromadb.PersistentClient(path="./repo_db")
collection = chroma_client.get_or_create_collection(name="my_codebase")

def search_codebase(query: str, limit: int = 3, target_repo: str = None) -> str:
    try:
        # Build the query arguments
        query_args = {
            "query_texts": [query],
            "n_results": limit
        }
        
        # If the LLM specifies a repo, filter the database search
        if target_repo:
            query_args["where"] = {"repo": target_repo}

        results = collection.query(**query_args)
        
        if not results["documents"][0]:
            return json.dumps({"results": "No relevant code found."})
        
        snippets = []
        for i in range(len(results["documents"][0])):
            repo_name = results["metadatas"][0][i]["repo"]
            file_path = results["metadatas"][0][i]["file"]
            content = results["documents"][0][i]
            
            snippets.append(f"Repository: {repo_name}\nFile: {file_path}\n{content}")
            
        return json.dumps({"results": snippets})
    except Exception as e:
        return json.dumps({"error": str(e)})

RAG_SCHEMA = {
    "name": "search_codebase",
    "description": "Semantic search across multiple local codebases. Use to find specific functions, logic, or architectural patterns.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query (e.g., 'database connection pool' or 'JWT authentication middleware')."
            },
            "limit": {
                "type": "integer",
                "description": "Number of snippets to return. Default 3."
            },
            "target_repo": {
                "type": "string",
                "description": "(Optional) The exact name of the repository to search within, if known."
            }
        },
        "required": ["query"]
    }
}

registry.register(
    name="search_codebase",
    toolset="development",
    schema=RAG_SCHEMA,
    handler=lambda args, **kw: search_codebase(
        query=args.get("query"),
        limit=args.get("limit", 3),
        target_repo=args.get("target_repo")
    )
)