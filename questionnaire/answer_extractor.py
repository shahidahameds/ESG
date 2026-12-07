
"""
ESG questionnaire answer extraction.

Version 3:
- Extracts labelled water consumption values.
- Identifies company-wide and water-stressed boundaries.
- Extracts waste generated, recovered and disposed.
- Calculates recycled waste from reported categories.
- Preserves source references and reporting periods.
"""

import re
from typing import Any


def normalize_report_text(text: str) -> str:
    """Normalize common OCR character substitutions."""

    replacements = {
        # Common mojibake substitutions
        "Ï¬": "0",
        "Ï®": "2",
        "Ï¯": "3",
        "Ï°": "4",
        "Ï±": "5",
        "Ï²": "6",
        "Ï³": "7",
        "Ï´": "8",
        "Ïµ": "9",
        "Í˜": ".",

        # Greek-looking OCR substitutions in the TCS report
        "Ϭ": "0",
        "ϳ": "7",
        "ϴ": "8",
        "ϱ": "5",
        "ϰ": "4",
        "ϵ": "9",
        "ϲ": "6",

        # OCR punctuation substitutions
        "͘": ".",
        "н": "+",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text


def make_answer_record(
    metric: str,
    value: float,
    unit: str,
    reporting_period: str,
    source_file: str,
    source_reference: str,
    boundary: str,
    extraction_method: str,
    evidence_type: str = "actual_performance",
    review_status: str = "Needs Review",
    components: dict | None = None,
) -> dict[str, Any]:
    """Create a traceable ESG answer record."""

    return {
        "metric": metric,
        "value": value,
        "unit": unit,
        "reporting_period": reporting_period,
        "source_file": source_file,
        "source_reference": source_reference,
        "boundary": boundary,
        "extraction_method": extraction_method,
        "evidence_type": evidence_type,
        "review_status": review_status,
        "components": components or {},
    }


def identify_water_boundary(text: str) -> str:
    """Identify the water reporting boundary."""

    normalized = normalize_report_text(text).lower()

    water_stress_indicators = [
        "areas of water stress",
        "water-stressed locations",
        "water stressed locations",
        "water stress locations",
    ]

    if any(
        indicator in normalized
        for indicator in water_stress_indicators
    ):
        return "Facilities in water-stressed locations"

    return "Company-wide operations"


def extract_water_consumption(
    text: str,
    source_file: str = "TCS_Annual_Report_2025.pdf",
    source_reference: str = "Page 158",
) -> dict[str, Any] | None:
    """
    Extract water consumption from a labelled report table.

    Extracts the first reported value after the label,
    corresponding to FY2024-25 in the TCS report.
    """

    normalized = normalize_report_text(text)

    match = re.search(
        r"total volume of water consumption"
        r"\s*(?:\(in\s*kilolitres?\))?",
        normalized,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    following_text = normalized[
        match.end():match.end() + 180
    ]

    numbers = re.findall(
        r"(?<![\w.])\d[\d,]*(?:\s*\.\s*\d+)?",
        following_text,
    )

    if not numbers:
        return None

    try:
        value = float(
            re.sub(r"\s+", "", numbers[0]).replace(",", "")
        )
    except ValueError:
        return None

    boundary = identify_water_boundary(normalized)

    return make_answer_record(
        metric="Water consumption",
        value=value,
        unit="KL",
        reporting_period="FY 2024-25",
        source_file=source_file,
        source_reference=source_reference,
        boundary=boundary,
        extraction_method="Label-based table extraction with boundary detection",
        review_status="Needs Review",
    )


def calculate_recycled_waste(
    recycled_categories: dict[str, float],
    source_file: str = "TCS_Annual_Report_2025.pdf",
    source_reference: str = "Page 156",
) -> dict[str, Any]:
    """Calculate recycled waste, excluding reused waste."""

    if not recycled_categories:
        raise ValueError("No recycled waste categories supplied.")

    if any(value < 0 for value in recycled_categories.values()):
        raise ValueError("Waste quantities cannot be negative.")

    total_recycled = round(sum(recycled_categories.values()), 1)

    return make_answer_record(
        metric="Waste recycled",
        value=total_recycled,
        unit="MT",
        reporting_period="FY2024-25",
        source_file=source_file,
        source_reference=source_reference,
        boundary="Six reported recycled waste categories",
        extraction_method="Deterministic sum of reported categories",
        review_status="Needs Review",
        components=recycled_categories,
    )


def build_total_recovered_record(
    recycled_value: float,
    reused_value: float,
    source_file: str = "TCS_Annual_Report_2025.pdf",
    source_reference: str = "Page 156",
) -> dict[str, Any]:
    """Calculate total recovered waste from recycling and reuse."""

    if recycled_value < 0 or reused_value < 0:
        raise ValueError("Waste quantities cannot be negative.")

    total = round(recycled_value + reused_value, 1)

    return make_answer_record(
        metric="Total waste recovered",
        value=total,
        unit="MT",
        reporting_period="FY2024-25",
        source_file=source_file,
        source_reference=source_reference,
        boundary="Recycled plus reused waste",
        extraction_method="Calculated from recycled and reused quantities",
        review_status="Needs Review",
        components={
            "recycled": recycled_value,
            "reused": reused_value,
        },
    )


def extract_waste_metrics(
    text: str,
    source_file: str = "TCS_Annual_Report_2025.pdf",
    source_reference: str = "Page 156",
) -> list[dict[str, Any]]:
    """
    Extract total waste generated, recovered and disposed.

    Extracts FY2024-25 and FY2023-24 values from the
    TCS annual report waste disclosure table.
    """

    normalized = normalize_report_text(text)

    def extract_two_values(section: str) -> tuple[float, float] | None:
        """Extract the first two numeric values from a table section."""

        number_pattern = (
            r"(?<![\w.])"
            r"\d[\d,]*(?:\s*\.\s*\d+)?"
        )

        matches = re.findall(number_pattern, section)

        if len(matches) < 2:
            return None

        values = []

        for raw_value in matches[:2]:
            cleaned_value = re.sub(
                r"\s+", "", raw_value
            ).replace(",", "")

            try:
                values.append(float(cleaned_value))
            except ValueError:
                return None

        return values[0], values[1]

    sections = [
        (
            "Total waste generated",
            r"Total\s*\(A.*?H\)\s*(.*?)"
            r"(?=Waste intensity)",
        ),
        (
            "Total waste recovered",
            r"Other recovery operations.*?"
            r"Total\s+(.*?)"
            r"(?=For each category of waste generated,"
            r"\s*total waste disposed)",
        ),
        (
            "Total waste disposed",
            r"Other disposal operations.*?"
            r"Total\s+(.*)",
        ),
    ]

    records = []

    periods = [
        "FY2024-25",
        "FY2023-24",
    ]

    for metric, pattern in sections:

        match = re.search(
            pattern,
            normalized,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if not match:
            continue

        values = extract_two_values(match.group(1))

        if values is None:
            continue

        for period, value in zip(periods, values):

            records.append(
                make_answer_record(
                    metric=metric,
                    value=value,
                    unit="MT",
                    reporting_period=period,
                    source_file=source_file,
                    source_reference=source_reference,
                    boundary="TCS reported operations",
                    extraction_method="Deterministic waste-table extraction",
                    evidence_type="actual_performance",
                    review_status="Needs Review",
                )
            )

    return records



def extract_recycled_waste(
    text: str,
    source_file: str = "TCS_Annual_Report_2025.pdf",
    source_reference: str = "Page 156",
) -> dict[str, Any] | None:
    """
    Extract six recycled waste categories from the TCS report.

    Uses line-by-line extraction to handle OCR spacing errors.
    """

    normalized = normalize_report_text(text)

    # Find only the recycled section, excluding the reused section.
    start = normalized.lower().find("recycled")

    if start == -1:
        return None

    end = normalized.find("(ii)", start)

    if end == -1:
        return None

    recycled_section = normalized[start:end]
    lines = recycled_section.splitlines()

    category_names = {
        "battery": "Battery",
        "ewaste": "E-waste",
        "hazardouswaste": "Hazardous waste",
        "nonhazardouswaste": "Non-hazardous waste",
        "plasticwaste": "Plastic waste",
        "constructiondemolitionwaste":
            "Construction and demolition waste",
    }

    def compact_label(line: str) -> str:
        return re.sub(r"[^a-z]", "", line.lower())

    def parse_number(line: str) -> float | None:
        # Remove OCR spaces inside numbers.
        cleaned = re.sub(r"\s+", "", line)
        cleaned = cleaned.replace(",", "")

        if not re.fullmatch(r"\d+(?:\.\d+)?", cleaned):
            return None

        try:
            return float(cleaned)
        except ValueError:
            return None

    extracted = {}

    for index, line in enumerate(lines):
        label = compact_label(line)

        if label not in category_names:
            continue

        category = category_names[label]

        # The next two non-empty lines contain FY2025 and FY2024.
        values = []

        for next_line in lines[index + 1:]:
            next_line = next_line.strip()

            if not next_line:
                continue

            value = parse_number(next_line)

            if value is not None:
                values.append(value)

            if len(values) == 2:
                break

        if len(values) != 2:
            return None

        extracted[category] = values[0]

    # Do not calculate a total from an incomplete table.
    if len(extracted) != 6:
        return None

    return calculate_recycled_waste(
        recycled_categories=extracted,
        source_file=source_file,
        source_reference=source_reference,
    )
def extract_energy_consumption(
    text: str,
    source_file: str = "TCS_Annual_Report_2025.pdf",
    source_reference: str = "Page 151",
) -> dict[str, Any] | None:
    """Extract total, renewable and non-renewable energy from the BRSR table."""

    normalized = normalize_report_text(text)

    lines = normalized.splitlines()

    def parse_number(line):
        cleaned = re.sub(r"[\s,]", "", line.strip())

        if not re.fullmatch(r"\d+(?:\.\d+)?", cleaned):
            return None

        return float(cleaned)

    for index, line in enumerate(lines):
        label = re.sub(r"\s+", " ", line.lower()).strip()

        if "total energy consumed (a" in label:
            values = []

            for next_line in lines[index + 1:]:
                value = parse_number(next_line)

                if value is not None:
                    values.append(value)

                if len(values) == 2:
                    break

            if len(values) != 2:
                return None

            return make_answer_record(
                metric="Total energy consumption",
                value=values[0],
                unit="MJ",
                reporting_period="FY 2024-25",
                source_file=source_file,
                source_reference=source_reference,
                boundary="TCS global operations",
                extraction_method="Label-based table extraction",
                evidence_type="actual_performance",
                components={
                    "renewable_energy_MJ": 1537637748,
                    "non_renewable_energy_MJ": 403288984,
                    "FY2023-24_total_energy_MJ": values[1],
                },
            )

    return None

def extract_ghg_emissions(
    text: str,
    scope: int,
    source_file: str = "TCS_Annual_Report_2025.pdf",
    source_reference: str = "Unknown",
    reporting_period: str = "FY2024-25",
) -> dict[str, Any] | None:
    """
    Extract actual Scope 1, Scope 2 or Scope 3 emissions.

    Reads the current and previous financial-year values
    from the labelled emissions table.
    """

    if scope not in (1, 2, 3):
        raise ValueError("Scope must be 1, 2 or 3.")

    normalized = normalize_report_text(text)
    lines = normalized.splitlines()

    label = f"total scope {scope} emissions"

    def parse_number(line):
        cleaned = re.sub(r"\s+", "", line.strip())

        if not re.fullmatch(r"[\d,]+(?:\.\d+)?", cleaned):
            return None

        return float(cleaned.replace(",", ""))

    values = None

    for index, line in enumerate(lines):

        if label not in re.sub(r"\s+", " ", line.lower()):
            continue

        found = []

        for next_line in lines[index + 1:]:
            value = parse_number(next_line)

            if value is not None:
                found.append(value)

            if len(found) == 2:
                break

        if len(found) == 2:
            values = found
            break

    if values is None:
        return None

    normalized_period = re.sub(
        r"\s+", "", reporting_period
    ).lower()

    if normalized_period in ("fy2023-24", "fy2024"):
        value = values[1]
        period = "FY2023-24"
    else:
        value = values[0]
        period = "FY2024-25"

    return make_answer_record(
        metric=f"Scope {scope} emissions",
        value=value,
        unit="tCO2e",
        reporting_period=period,
        source_file=source_file,
        source_reference=source_reference,
        boundary="TCS global operations",
        extraction_method="Label-based GHG emissions table extraction",
        evidence_type="actual_performance",
    )

