
from pathlib import Path
from openpyxl import load_workbook
import re

from rag.retrieval import hybrid_search
from questionnaire.evidence_classifier import classify_evidence

from questionnaire.answer_extractor import (
    extract_water_consumption,
    extract_waste_metrics,
    extract_recycled_waste,
    extract_ghg_emissions,
    extract_energy_consumption,
)


REQUIRED_COLUMNS = [
    "question id",
    "esg category",
    "question",
]


def load_questionnaire(file_path: str) -> list[dict]:
    """Read ESG questions dynamically from an Excel questionnaire."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Questionnaire not found: {path}")

    workbook = load_workbook(path, data_only=True)
    questions = []

    for sheet in workbook.worksheets:
        if sheet.sheet_state == "hidden":
            continue

        rows = sheet.iter_rows(values_only=True)
        headers = next(rows, None)

        if not headers:
            continue

        column_map = {
            str(header).strip().lower(): index
            for index, header in enumerate(headers)
            if header is not None
        }

        if not all(
            column in column_map
            for column in REQUIRED_COLUMNS
        ):
            continue

        for row_number, row in enumerate(rows, start=2):
            question = row[column_map["question"]]

            if not question or not str(question).strip():
                continue

            question_id = row[column_map["question id"]]
            category = row[column_map["esg category"]]

            questions.append({
                "question_id": str(
                    question_id or f"Q-{row_number}"
                ),
                "category": str(category or "Uncategorized"),
                "question": str(question).strip(),
                "sheet_name": sheet.title,
                "row_number": row_number,
                "answer": None,
                "answer_record": None,
                "evidence": [],
                "review_status": "Pending",
            })

    if not questions:
        raise ValueError("No valid ESG questions found.")

    return questions


def periods_match(actual_period, requested_period) -> bool:
    """Compare reporting periods regardless of spacing or case."""

    actual = re.sub(
        r"\s+", "", str(actual_period)
    ).lower()

    requested = re.sub(
        r"\s+", "", str(requested_period)
    ).lower()

    return actual == requested


def detect_requested_scope(question: str) -> int | None:
    """Identify whether a question requests Scope 1, 2 or 3."""

    question_text = str(question).lower()

    patterns = {
        1: [
            r"\bscope\s*1\b",
            r"\bscope one\b",
        ],
        2: [
            r"\bscope\s*2\b",
            r"\bscope two\b",
        ],
        3: [
            r"\bscope\s*3\b",
            r"\bscope three\b",
        ],
    }

    for scope, scope_patterns in patterns.items():
        if any(
            re.search(pattern, question_text)
            for pattern in scope_patterns
        ):
            return scope

    return None


def get_source_reference(page_item: dict) -> str:
    """Build a consistent source reference for extracted evidence."""

    page_number = page_item.get("page")

    if page_number is not None:
        return f"Page {page_number}"

    return (
        page_item.get("reference")
        or page_item.get("source_reference")
        or "Unknown"
    )


def extract_ghg_answer(
    question: str,
    full_document_items: list[dict],
    requested_period: str,
) -> dict | None:
    """
    Extract Scope 1, Scope 2 or Scope 3 emissions from
    complete extracted document pages.

    The extraction is based on the source report's labelled
    emissions table. It does not estimate missing values.
    """

    scope_number = detect_requested_scope(question)

    if scope_number is None:
        return None

    label = f"total scope {scope_number} emissions"

    for page_item in full_document_items:

        full_text = page_item.get("text", "")

        if not full_text:
            continue

        normalized_text = re.sub(
            r"\s+", " ", str(full_text).lower()
        )

        if label not in normalized_text:
            continue

        source_reference = get_source_reference(page_item)

        record = extract_ghg_emissions(
            text=full_text,
            scope=scope_number,
            source_file=page_item.get(
                "source_file",
                "TCS_Annual_Report_2025.pdf",
            ),
            source_reference=source_reference,
            reporting_period=requested_period,
        )

        if (
            record
            and periods_match(
                record.get("reporting_period"),
                requested_period,
            )
        ):
            return record

    return None


def extract_supported_answer(
    question: str,
    evidence_items: list[dict],
    full_document_items: list[dict] | None = None,
) -> dict | None:
    """
    Extract supported GHG, energy, water and waste answers.

    Complete document pages are used for table-based extraction.
    Retrieved evidence is used for other supported metric extraction.
    """

    question_text = str(question).lower()
    full_document_items = full_document_items or []

    requested_period = (
        "FY2023-24"
        if "2023-24" in question_text
        or "2023–24" in question_text
        else "FY2024-25"
    )

    # ---------------------------------------------------------
    # 1. GHG EMISSIONS: SCOPE 1, SCOPE 2 AND SCOPE 3
    # ---------------------------------------------------------

    scope_number = detect_requested_scope(question)

    if scope_number is not None:

        ghg_record = extract_ghg_answer(
            question=question,
            full_document_items=full_document_items,
            requested_period=requested_period,
        )

        if ghg_record is not None:
            return ghg_record

    # ---------------------------------------------------------
    # 2. ENERGY CONSUMPTION
    # ---------------------------------------------------------

    if "energy" in question_text:

        for page_item in full_document_items:

            full_text = page_item.get("text", "")

            if "total energy consumed" not in full_text.lower():
                continue

            source_reference = get_source_reference(page_item)

            record = extract_energy_consumption(
                text=full_text,
                source_file=page_item.get(
                    "source_file",
                    "TCS_Annual_Report_2025.pdf",
                ),
                source_reference=source_reference,
            )

            if (
                record
                and periods_match(
                    record.get("reporting_period"),
                    requested_period,
                )
            ):
                return record

    # ---------------------------------------------------------
    # 3. RECYCLED WASTE
    # ---------------------------------------------------------

    is_recycled_question = any(
        phrase in question_text
        for phrase in [
            "waste recycled",
            "recycled waste",
            "quantity of waste recycled",
            "amount of waste recycled",
            "how much waste was recycled",
        ]
    )

    if is_recycled_question:

        for page_item in full_document_items:

            full_text = page_item.get("text", "")

            if not full_text:
                continue

            source_reference = get_source_reference(page_item)

            record = extract_recycled_waste(
                text=full_text,
                source_file=page_item.get(
                    "source_file",
                    "TCS_Annual_Report_2025.pdf",
                ),
                source_reference=source_reference,
            )

            if (
                record
                and periods_match(
                    record.get("reporting_period"),
                    requested_period,
                )
            ):
                return record

    # ---------------------------------------------------------
    # 4. OTHER WASTE METRICS
    # ---------------------------------------------------------

    waste_metric = None

    if any(word in question_text for word in [
        "total waste recovered",
        "waste recovered",
        "recycling and re-use",
        "recycling and reuse",
        "recycled or reused",
    ]):
        waste_metric = "Total waste recovered"

    elif any(word in question_text for word in [
        "waste disposed",
        "waste disposal",
        "total waste disposed",
    ]):
        waste_metric = "Total waste disposed"

    elif any(word in question_text for word in [
        "waste generated",
        "total waste generation",
    ]):
        waste_metric = "Total waste generated"

    # ---------------------------------------------------------
    # 5. WATER AND OTHER WASTE EXTRACTION
    # ---------------------------------------------------------

    for evidence in evidence_items:

        if not evidence.get("metric_relevant"):
            continue

        text = evidence.get("text", "")
        source_file = evidence.get("source_file", "")

        source_reference = (
            evidence.get("source_reference")
            or evidence.get("reference")
            or "Unknown"
        )

        # Water consumption
        if any(word in question_text for word in [
            "water consumption",
            "water consumed",
            "consumption of water",
        ]):

            answer = extract_water_consumption(
                text=text,
                source_file=source_file,
                source_reference=source_reference,
            )

            if (
                answer
                and periods_match(
                    answer.get("reporting_period"),
                    requested_period,
                )
            ):
                return answer

        # Other waste metrics
        if waste_metric:

            waste_records = extract_waste_metrics(
                text=text,
                source_file=source_file,
                source_reference=source_reference,
            )

            for record in waste_records:

                if (
                    record.get("metric") == waste_metric
                    and periods_match(
                        record.get("reporting_period"),
                        requested_period,
                    )
                ):
                    return record

    return None


def retrieve_question_evidence(
    questions: list[dict],
    extracted_items: list[dict],
    top_k: int = 5,
) -> list[dict]:
    """Retrieve evidence, classify it, and extract supported answers."""

    processed_questions = []

    for question_item in questions:

        query = (
            f"{question_item['category']} "
            f"{question_item['question']}"
        )

        # Hybrid semantic and keyword retrieval
        results = hybrid_search(
            query=query,
            documents=extracted_items,
            top_k=top_k,
        )

        evidence = []

        for result in results:

            text = result.get("text", "")

            classification = classify_evidence(text)

            relevance = check_metric_relevance(
                question_item["question"],
                text,
            )

            evidence.append({
                "text": text,
                "source_file": result.get("source_file", ""),
                "source_reference": result.get(
                    "reference",
                    result.get("source_reference", ""),
                ),
                "hybrid_score": result.get("hybrid_score", 0),
                "semantic_similarity": result.get(
                    "semantic_similarity", 0
                ),
                "evidence_type": classification[
                    "evidence_type"
                ],
                "classification_confidence": classification[
                    "classification_confidence"
                ],
                "metric_relevant": relevance[
                    "metric_relevant"
                ],
                "matched_metric": relevance[
                    "matched_metric"
                ],
            })

        relevant_evidence = [
            item
            for item in evidence
            if item["metric_relevant"]
        ]

        # Extract answer using complete pages and retrieved evidence
        answer_record = extract_supported_answer(
            question_item["question"],
            relevant_evidence,
            extracted_items,
        )

        if answer_record is not None:

            answer = (
                f"{answer_record['value']:,.1f} "
                f"{answer_record['unit']}"
            )

            # All extracted answers require human verification.
            review_status = "Needs Review"

        elif not evidence:

            answer = None
            review_status = "Not Found"

        else:

            answer = None
            review_status = "Needs Review"

        updated_question = {
            **question_item,
            "answer": answer,
            "answer_record": answer_record,
            "evidence": evidence,
            "relevant_evidence": relevant_evidence,
            "review_status": review_status,
        }

        processed_questions.append(updated_question)

    return processed_questions


def check_metric_relevance(
    question: str,
    evidence_text: str,
) -> dict:
    """
    Check whether retrieved evidence supports the requested ESG metric.

    This checks metric relevance only, not year, value, unit,
    reporting boundary, or completeness.
    """

    question_lower = re.sub(
        r"\s+", " ", question.lower()
    )

    evidence_lower = re.sub(
        r"\s+", " ", evidence_text.lower()
    )

    metric_patterns = {
        "scope 1": [
            r"\bscope\s*1\b",
            r"\bscope one\b",
            r"\bdirect ghg emissions\b",
            r"\bdirect greenhouse gas emissions\b",
        ],

        "scope 2": [
            r"\bscope\s*2\b",
            r"\bscope two\b",
            r"\bindirect ghg emissions\b",
            r"\bpurchased electricity\b",
            r"\bpurchased steam\b",
            r"\bpurchased heat\b",
            r"\bpurchased cooling\b",
        ],

        "scope 3": [
            r"\bscope\s*3\b",
            r"\bscope three\b",
            r"\bvalue chain emissions\b",
            r"\bother indirect emissions\b",
        ],

        "energy": [
            r"\benergy consumption\b",
            r"\benergy consumed\b",
            r"\btotal energy used\b",
            r"\belectricity consumption\b",
            r"\benergy consumed during\b",
        ],

        "water": [
            r"\bwater consumption\b",
            r"\bwater consumed\b",
            r"\bconsumption of water\b",
            r"\btotal water consumed\b",
        ],

        "waste": [
            r"\bwaste recycled\b",
            r"\brecycled waste\b",
            r"\bwaste recycling\b",
            r"\bwaste .* recycled\b",
            r"\bdisposed through recycling\b",
            r"\brecycling of waste\b",
        ],
    }

    requested_metrics = [
        metric
        for metric in metric_patterns
        if metric in question_lower
    ]

    if not requested_metrics:
        return {
            "metric_relevant": False,
            "matched_metric": None,
        }

    for metric in requested_metrics:

        patterns = metric_patterns[metric]

        if any(
            re.search(pattern, evidence_lower)
            for pattern in patterns
        ):

            return {
                "metric_relevant": True,
                "matched_metric": metric,
            }

    return {
        "metric_relevant": False,
        "matched_metric": None,
    }
