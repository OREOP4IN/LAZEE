import os
import chromadb
from git import Repo

# Setup local vector store
chroma_client = chromadb.PersistentClient(path="./repo_db")
collection = chroma_client.get_or_create_collection(name="my_codebase")

# 1. Define all your repositories here
REPOS = [
    "https://github.com/OREOP4IN/A11y-Ally.git",
    # Add as many public or private repository URLs as you want
]

BASE_DIR = "./temp_repos"

def clone_and_index():
    if not os.path.exists(BASE_DIR):
        os.makedirs(BASE_DIR)

    valid_extensions = {".js", ".jsx", ".py", ".php", ".html", ".css", ".ts", ".tsx"}

    for url in REPOS:
        # Extract the repository name from the URL
        repo_name = url.split("/")[-1].replace(".git", "")
        local_path = os.path.join(BASE_DIR, repo_name)

        print(f"Processing repository: {repo_name}")
        if not os.path.exists(local_path):
            Repo.clone_from(url, local_path)
        else:
            repo = Repo(local_path)
            repo.remotes.origin.pull()
            
        docs = []
        metadata = []
        ids = []

        for root, dirs, files in os.walk(local_path):
            # Ignore heavy dependencies and compiled builds
            if any(ignored in root for ignored in [".git", "node_modules", "vendor", "dist", "build", ".next"]):
                continue
                
            for file in files:
                ext = os.path.splitext(file)[1]
                if ext in valid_extensions:
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                            
                        # Only index files that actually have content
                        if content.strip():
                            docs.append(content)
                            
                            # Clean the file path for the metadata
                            rel_path = file_path.replace(local_path + "/", "")
                            
                            # Tag the vector with the specific repository name
                            metadata.append({"repo": repo_name, "file": rel_path})
                            
                            # Create a unique ID combining repo and path
                            ids.append(f"{repo_name}::{rel_path}")
                    except Exception as e:
                        print(f"Error reading {file_path}: {e}")

        # Batch upsert to handle massive repositories without memory crashes
        if docs:
            batch_size = 150
            for i in range(0, len(docs), batch_size):
                collection.upsert(
                    documents=docs[i:i+batch_size],
                    metadatas=metadata[i:i+batch_size],
                    ids=ids[i:i+batch_size]
                )
            print(f"Successfully indexed {len(docs)} files for {repo_name}.")

if __name__ == "__main__":
    clone_and_index()