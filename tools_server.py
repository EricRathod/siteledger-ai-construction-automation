"""Local read-only MCP interface. Does not expose document text."""

from mcp.server.fastmcp import FastMCP
from app import register

mcp = FastMCP("SiteLedger")


@mcp.tool()
def review_counts() -> dict:
    """Count documents by status without returning their contents."""
    docs = register()["docs"]
    return {
        s: sum(d["status"] == s for d in docs)
        for s in ["Pending", "Approved", "Rejected"]
    }


@mcp.tool()
def field_gaps() -> dict:
    """List pending record IDs with missing or invalid field names."""
    return {
        str(d["id"]): d["flags"]
        for d in register()["docs"]
        if d["status"] == "Pending" and d["flags"]
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")
