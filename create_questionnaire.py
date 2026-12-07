from openpyxl import Workbook
from pathlib import Path

output_path = Path("data/questionnaires/sample_esg_questionnaire.xlsx")
output_path.parent.mkdir(parents=True, exist_ok=True)

workbook = Workbook()
sheet = workbook.active
sheet.title = "ESG Questionnaire"

headers = [
    "Question ID",
    "ESG Category",
    "Question",
    "Answer",
    "Evidence Source",
    "Page Reference",
    "Confidence",
    "Review Status"
]

sheet.append(headers)

questions = [
    ["Q001", "Environment", "What is the company's total energy consumption?"],
    ["Q002", "Climate", "What are the company's Scope 1 emissions?"],
    ["Q003", "Climate", "What are the company's Scope 2 emissions?"],
    ["Q004", "Water", "What is the company's total water consumption?"],
    ["Q005", "Waste", "How much waste was recycled?"],
]

for question in questions:
    sheet.append(question + ["", "", "", "", "Pending"])

workbook.save(output_path)

print(f"Questionnaire created successfully: {output_path}")
