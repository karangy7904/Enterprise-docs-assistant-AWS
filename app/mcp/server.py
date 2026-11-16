from mcp.server.fastmcp import FastMCP
from app.pipeline.opensearch_store import search

mcp = FastMCP("Enterprise Documentation Search")

@mcp.tool()
def search_knowledge_base(query: str, top_k: int = 5) -> list[dict]:
    """Search indexed documentation and return evidence passages with source metadata."""
    return search(query, top_k)

if __name__ == "__main__":
    mcp.run()
