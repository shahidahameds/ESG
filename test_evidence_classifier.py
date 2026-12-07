
from questionnaire.evidence_classifier import classify_evidence

examples = [
    "The company commits to reduce Scope 1 and Scope 2 emissions by 90% by FY2030.",
    "The company reported Scope 1 emissions and achieved a reduction during FY2025.",
    "The company follows an environmental sustainability policy.",
    "The company conducted several environmental awareness programmes."
]

for text in examples:
    result = classify_evidence(text)

    print("\nEvidence:", text)
    print("Classification:", result["evidence_type"])
    print("Confidence:", result["classification_confidence"])
