
from unittest.mock import patch

from agents.all_agents import esg_mapping_agent


def test_conflicting_esg_values_are_flagged():

    candidate_90 = {
        "metric": "scope_1_and_2_emissions_reduction_target",
        "value": 90.0,
        "unit": "%",
        "metric_type": "target",
        "reporting_year": None,
        "baseline_year": "FY 2016",
        "target_year": "FY 2030",
        "context": "Target disclosed as 90%.",
    }

    candidate_85 = {
        "metric": "scope_1_and_2_emissions_reduction_target",
        "value": 85.0,
        "unit": "%",
        "metric_type": "target",
        "reporting_year": None,
        "baseline_year": "FY 2016",
        "target_year": "FY 2030",
        "context": "Target disclosed as 85%.",
    }

    extracted_items = [
        {
            "text": "First synthetic disclosure",
            "source_file": "test_report.pdf",
            "reference": "Page 10",
            "source_type": "pdf",
        },
        {
            "text": "Second synthetic disclosure",
            "source_file": "test_report.pdf",
            "reference": "Page 20",
            "source_type": "pdf",
        },
    ]

    with patch(
        "agents.all_agents.extract_esg_metrics",
        side_effect=[[candidate_90], [candidate_85]],
    ):
        result = esg_mapping_agent({
            "extracted_items": extracted_items,
            "agent_logs": [],
        })

    metrics = result["esg_metrics"]

    assert len(metrics) == 1

    metric = metrics[0]

    assert metric["conflict_detected"] is True
    assert metric["value"] is None
    assert set(metric["conflicting_values"]) == {90.0, 85.0}
    assert len(metric["evidence_sources"]) == 2
    assert metric["unique_evidence_count"] == 2

    print("Conflict detection test passed!")
    print("Conflicting values:", metric["conflicting_values"])
    print("Evidence references:", [
        source["source_reference"]
        for source in metric["evidence_sources"]
    ])
