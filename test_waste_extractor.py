
from extraction.document_parser import extract_document
from questionnaire.answer_extractor import extract_waste_metrics

items = extract_document(
    "data/documents/TCS_Annual_Report_2025.pdf"
)

page_156 = next(
    (
        item for item in items
        if item.get("page") == 156
    ),
    None,
)

if page_156 is None:
    print("ERROR: PDF Page 156 not found.")
else:
    records = extract_waste_metrics(
        text=page_156.get("text", ""),
        source_file="TCS_Annual_Report_2025.pdf",
        source_reference=page_156.get("reference", "Page 156"),
    )

    for record in records:
        print("-" * 50)
        print("Metric:", record["metric"])
        print("Value:", record["value"], record["unit"])
        print("Period:", record["reporting_period"])
        print("Source:", record["source_reference"])
        print("Status:", record["review_status"])
