
from pathlib import Path
from typing import Any

import pymupdf # PyMuPDF
import openpyxl
from docx import Document


SUPPORTED_EXTENSIONS = {".pdf", ".xlsx", ".xlsm", ".docx"}


def extract_pdf(file_path: str) -> list[dict[str, Any]]:
    """Extract text from each PDF page, preserving page references."""
    results = []

    with pymupdf.open(file_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            text = page.get_text("text")
            text = text.replace("\u00a0", " ")
            text = text.replace("й", "%")

            if text:
                results.append({
                    "text": text,
                    "source_file": Path(file_path).name,
                    "source_type": "pdf",
                    "reference": f"Page {page_number}",
                    "page": page_number,
                    "sheet": None,
                    "cell": None,
                    "confidence": 1.0,
                })

    return results


def extract_excel(file_path: str) -> list[dict[str, Any]]:
    """Extract populated cells from every worksheet, including hidden sheets."""
    results = []

    workbook = openpyxl.load_workbook(
        file_path,
        data_only=False,
        read_only=False,
    )

    for sheet in workbook.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                value = cell.value

                if value is None:
                    continue

                # Preserve formulas rather than silently replacing them.
                text = str(value).strip()

                if not text:
                    continue

                results.append({
                    "text": text,
                    "source_file": Path(file_path).name,
                    "source_type": "excel",
                    "reference": f"Sheet: {sheet.title}, Cell: {cell.coordinate}",
                    "page": None,
                    "sheet": sheet.title,
                    "cell": cell.coordinate,
                    "confidence": 1.0,
                    "is_formula": (
                        isinstance(value, str) and value.startswith("=")
                    ),
                })

    workbook.close()
    return results


def extract_word(file_path: str) -> list[dict[str, Any]]:
    """Extract paragraphs and tables from a Word document."""
    results = []
    document = Document(file_path)

    for index, paragraph in enumerate(document.paragraphs, start=1):
        text = paragraph.text.strip()

        if text:
            results.append({
                "text": text,
                "source_file": Path(file_path).name,
                "source_type": "word",
                "reference": f"Paragraph {index}",
                "page": None,
                "sheet": None,
                "cell": None,
                "confidence": 1.0,
            })

    for table_index, table in enumerate(document.tables, start=1):
        for row_index, row in enumerate(table.rows, start=1):
            for col_index, cell in enumerate(row.cells, start=1):
                text = cell.text.strip()

                if text:
                    results.append({
                        "text": text,
                        "source_file": Path(file_path).name,
                        "source_type": "word",
                        "reference": (
                            f"Table {table_index}, "
                            f"Row {row_index}, Column {col_index}"
                        ),
                        "page": None,
                        "sheet": None,
                        "cell": None,
                        "confidence": 1.0,
                    })

    return results


def extract_document(file_path: str) -> list[dict[str, Any]]:
    """Automatically identify the file type and extract its contents."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf(str(path))

    if extension in {".xlsx", ".xlsm"}:
        return extract_excel(str(path))

    if extension == ".docx":
        return extract_word(str(path))

    raise ValueError(
        f"Unsupported file type: {extension}. "
        f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
    )


if __name__ == "__main__":
    # Quick local test: place a sample document in data/documents.
    sample_folder = Path("data/documents")

    for file_path in sample_folder.iterdir():
        if file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            try:
                extracted = extract_document(str(file_path))
                print(f"\nFile: {file_path.name}")
                print(f"Extracted items: {len(extracted)}")

                for item in extracted[:3]:
                    print(item["reference"], ":", item["text"][:150])

            except Exception as error:
                print(f"Error processing {file_path.name}: {error}")
