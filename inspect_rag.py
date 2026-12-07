
from extraction.document_parser import extract_document
from agents.all_agents import rag_agent

document_path = "data/documents/TCS_Annual_Report_2025.pdf"

print("Extracting TCS report...")
items = extract_document(document_path)

print(f"Extracted {len(items)} evidence items.")

print("\nRunning Hybrid RAG...")
result = rag_agent({
    "extracted_items": items,
    "agent_logs": [],
})

evidence = result["retrieved_evidence"]

print(f"\nRetrieved {len(evidence)} evidence items.")

print("\nTOP 10 RETRIEVED RESULTS")
print("=" * 70)

for index, item in enumerate(evidence[:10], start=1):
    print(f"\nRank: {index}")
    print(f"Hybrid score: {item.get('hybrid_score')}")
    print(f"Categories: {item.get('matched_categories')}")
    print(f"Source: {item.get('source_file')}")
    print(f"Page: {item.get('reference', item.get('source_reference'))}")
    print(f"Text: {item.get('text', '')[:500]}")
    print("-" * 70)
