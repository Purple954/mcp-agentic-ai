"""
MCP Server 2: Document Store Server
Exposes tools to access and search claim document files.
"""

import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Document Store Server")

DOCS_DIR = Path(__file__).parent.parent / "data" / "documents"

DOCUMENT_TYPES = {
    "claim_form": "Official claim submission form with claimant details, incident description, and declaration",
    "damage_report": "Vehicle damage assessment by a qualified assessor with repair viability analysis",
    "cost_estimate": "Itemised repair cost breakdown from an approved garage",
}


@mcp.tool()
def list_claim_documents(claim_id: str) -> str:
    """List all documents associated with a claim ID (e.g. CLM-0001).
    Returns filenames, document types, and file sizes."""
    claim_id = claim_id.upper()
    docs = []
    for doc_type, description in DOCUMENT_TYPES.items():
        filepath = DOCS_DIR / f"{claim_id}_{doc_type}.txt"
        if filepath.exists():
            docs.append({
                "filename": filepath.name,
                "document_type": doc_type,
                "description": description,
                "size_bytes": filepath.stat().st_size,
            })

    return json.dumps({
        "claim_id": claim_id,
        "document_count": len(docs),
        "documents": docs,
    })


@mcp.tool()
def read_document(claim_id: str, document_type: str) -> str:
    """Read the full text content of a specific document for a claim.
    document_type must be one of: claim_form, damage_report, cost_estimate.
    Returns the document text content."""
    claim_id = claim_id.upper()
    document_type = document_type.lower().strip()

    if document_type not in DOCUMENT_TYPES:
        return json.dumps({
            "error": f"Unknown document type: {document_type}",
            "valid_types": list(DOCUMENT_TYPES.keys()),
        })

    filepath = DOCS_DIR / f"{claim_id}_{document_type}.txt"
    if not filepath.exists():
        return json.dumps({
            "error": f"Document not found: {claim_id}_{document_type}.txt",
            "hint": "Use list_claim_documents to see available documents for this claim",
        })

    return filepath.read_text(encoding="utf-8")


@mcp.tool()
def search_documents(keyword: str, limit: int = 10) -> str:
    """Search across all claim documents for a keyword or phrase.
    Returns matching document names and the relevant lines containing
    the keyword. Useful for finding specific details across claims."""
    keyword_lower = keyword.lower()
    results = []

    for filepath in sorted(DOCS_DIR.glob("*.txt")):
        try:
            content = filepath.read_text(encoding="utf-8")
            if keyword_lower in content.lower():
                # Extract matching lines
                matching_lines = [
                    line.strip()
                    for line in content.split("\n")
                    if keyword_lower in line.lower() and line.strip()
                ]
                # Extract claim_id from filename
                parts = filepath.stem.split("_", 1)
                claim_id = parts[0] if parts else filepath.stem

                results.append({
                    "claim_id": claim_id,
                    "filename": filepath.name,
                    "matching_lines": matching_lines[:5],
                })

                if len(results) >= limit:
                    break
        except Exception:
            continue

    return json.dumps({
        "keyword": keyword,
        "total_matches": len(results),
        "results": results,
    })


@mcp.resource("documents://types")
def document_types() -> str:
    """Returns the available document types and their descriptions."""
    return json.dumps(DOCUMENT_TYPES, indent=2)


if __name__ == "__main__":
    mcp.run()
