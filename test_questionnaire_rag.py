
from questionnaire.questionnaire_engine import (
    load_questionnaire,
    retrieve_question_evidence
)

from extraction.document_parser import extract_document


QUESTIONNAIRE_PATH = (
    "data/questionnaires/sample_esg_questionnaire.xlsx"
)

DOCUMENT_PATH = "data/documents/TCS_Annual_Report_2025.pdf"


print("Loading questionnaire...")
questions = load_questionnaire(QUESTIONNAIRE_PATH)

print("Extracting company report...")
extracted_items = extract_document(DOCUMENT_PATH)

print("Retrieving evidence using Hybrid RAG...")

results = retrieve_question_evidence(
    questions=questions,
    extracted_items=extracted_items,
    top_k=5
)

for item in results:

    print("\n" + "=" * 70)
    print("Question:", item["question_id"])
    print(item["question"])
    print("Status:", item["review_status"])
    print("Evidence count:", len(item["evidence"]))

    print("\n--- EXTRACTED ANSWER ---")

    if item.get("answer_record"):
        print("Answer:", item.get("answer"))

        record = item["answer_record"]

        print("Metric:", record.get("metric"))
        print("Value:", record.get("value"))
        print("Unit:", record.get("unit"))
        print("Reporting Period:", record.get("reporting_period"))
        print("Source:", record.get("source_file"))
        print("Source Reference:", record.get("source_reference"))
        print("Boundary:", record.get("boundary"))
        print("Extraction Method:", record.get("extraction_method"))
        print("Review Status:", record.get("review_status"))
    else:
        print("No supported automatic answer extracted.")

    print("\n--- RELEVANT EVIDENCE ---")

    for evidence in item["relevant_evidence"]:

        print("\nSource:", evidence["source_file"])
        print("Reference:", evidence["source_reference"])
        print("Metric Relevant:", evidence["metric_relevant"])
        print("Matched Metric:", evidence["matched_metric"])
        print("Evidence Type:", evidence["evidence_type"])
        print(
            "Classification Confidence:",
            evidence["classification_confidence"]
        )
        print("Text:", evidence["text"][:500])

    print("\n--- OTHER RETRIEVED EVIDENCE ---")

    for evidence in item["evidence"]:

        if evidence["metric_relevant"]:
            continue

        print(
            evidence["source_reference"],
            "|",
            evidence["evidence_type"],
            "|",
            evidence["text"][:180]
        )

