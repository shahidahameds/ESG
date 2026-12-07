
from questionnaire.questionnaire_engine import load_questionnaire

file_path = "data/questionnaires/sample_esg_questionnaire.xlsx"

questions = load_questionnaire(file_path)

print(f"\nTotal questions loaded: {len(questions)}")

for item in questions:
    print("\nQuestion ID:", item["question_id"])
    print("Category:", item["category"])
    print("Question:", item["question"])
    print("Status:", item["review_status"])
