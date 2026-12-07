
from pathlib import Path

from extraction.document_parser import extract_document
from questionnaire.answer_extractor import extract_ghg_emissions


PDF_PATH = Path("data/documents/TCS_Annual_Report_2025.pdf")

EXPECTED = {
    1: 20494.8,
    2: 55599.0,
    3: 523810.0,
}


def main():
    if not PDF_PATH.exists():
        raise FileNotFoundError(PDF_PATH)

    print("Extracting TCS annual report...")

    extracted_items = extract_document(str(PDF_PATH))

    results = {}

    for scope in (1, 2, 3):

        print("\n" + "=" * 60)
        print(f"SCOPE {scope} EXTRACTION")
        print("=" * 60)

        label = f"total scope {scope} emissions"
        record = None

        for item in extracted_items:

            text = item.get("text", "")

            if label not in text.lower():
                continue

            page = item.get("page", "Unknown")

            candidate = extract_ghg_emissions(
                text=text,
                scope=scope,
                source_file=PDF_PATH.name,
                source_reference=f"Page {page}",
                reporting_period="FY2024-25",
            )

            if candidate is not None:
                record = candidate
                break

        if record:

            results[scope] = record["value"]

            for key, value in record.items():
                print(f"{key}: {value}")

            if record["value"] == EXPECTED[scope]:
                print("Validation: PASSED")
            else:
                print(
                    f"Validation: CHECK "
                    f"(expected {EXPECTED[scope]})"
                )

        else:
            print("Extraction failed.")

    print("\n" + "=" * 60)
    print("FINAL GHG EXTRACTION SUMMARY")
    print("=" * 60)

    for scope, expected in EXPECTED.items():

        actual = results.get(scope)

        status = (
            "PASSED"
            if actual == expected
            else "FAILED"
        )

        print(
            f"Scope {scope}: "
            f"{actual} tCO2e | {status}"
        )

    print("\nTest completed.")


if __name__ == "__main__":
    main()
