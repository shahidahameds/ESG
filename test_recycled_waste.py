
from extraction.document_parser import extract_document
from questionnaire.answer_extractor import extract_recycled_waste

items = extract_document(
    "data/documents/TCS_Annual_Report_2025.pdf"
)

page = next(
    (item for item in items if item.get("page") == 156),
    None,
)

if page is None:
    print("Page 156 not found.")
else:
    result = extract_recycled_waste(
        text=page.get("text", ""),
        source_file="TCS_Annual_Report_2025.pdf",
        source_reference=page.get("reference", "Page 156"),
    )

    if result:
        print("Metric:", result["metric"])
        print("Value:", result["value"], result["unit"])
        print("Period:", result["reporting_period"])
        print("Components:", result["components"])
        print("Source:", result["source_reference"])
    else:
        print("Waste categories could not be extracted.")
