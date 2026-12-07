
from pathlib import Path
from openpyxl import load_workbook


REQUIRED_COLUMNS = ["Question ID", "ESG Category", "Question"]


def load_questionnaire(file_path: str) -> list[dict]:
    """
    Read ESG questions dynamically from an Excel questionnaire.
    Supports different question counts and additional columns.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Questionnaire not found: {path}")

    if path.suffix.lower() not in [".xlsx", ".xlsm"]:
        raise ValueError("Only .xlsx and .xlsm questionnaires are supported.")

    workbook = load_workbook(path, data_only=True)

    questions = []

    for sheet in workbook.worksheets:
        if sheet.sheet_state == "hidden":
            continue

        rows = sheet.iter_rows(values_only=True)

        headers = next(rows, None)

        if not headers:
            continue

        normalized_headers = [
            str(header).strip().lower() if header is not None else ""
            for header in headers
        ]

        column_map = {
            name: index
            for index, name in enumerate(normalized_headers)
            if name
        }

        if not all(
            column.lower() in column_map
            for column in REQUIRED_COLUMNS
        ):
            continue

        for row_number, row in enumerate(rows, start=2):

            question_id = row[column_map["question id"]]
            category = row[column_map["esg category"]]
            question_text = row[column_map["question"]]

            if not question_text:
                continue

            questions.append({
                "question_id": str(question_id or f"Q-{sheet.title}-{row_number}"),
                "category": str(category or "Uncategorized"),
                "question": str(question_text).strip(),
                "sheet_name": sheet.title,
                "row_number": row_number,
                "answer": None,
                "evidence": [],
                "review_status": "Pending"
            })

    if not questions:
        raise ValueError(
            "No valid ESG questions found. "
            "Check that the workbook contains Question ID, "
            "ESG Category and Question columns."
        )

    return questions
