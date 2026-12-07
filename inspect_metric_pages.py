from extraction.document_parser import extract_document

items = extract_document(
    "data/documents/TCS_Annual_Report_2025.pdf"
)

for item in items:
    reference = item.get(
        "reference",
        item.get("source_reference", "")
    )

    if str(reference) in ["Page 156", "Page 157", "Page 158"]:
        print("\n" + "=" * 70)
        print("REFERENCE:", reference)
        print(item.get("text", ""))
