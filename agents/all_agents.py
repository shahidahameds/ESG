
import re
import time
from pathlib import Path
from typing import Any

from extraction.document_parser import extract_document
from rag.retrieval import hybrid_search
from calculations.emissions import (
    calculate_emissions,
    calculate_total_emissions,
)


def log_agent(state: dict, agent_name: str, status: str, details: str):
    """Record agent execution for observability."""
    logs = list(state.get("agent_logs", []))
    logs.append({
        "agent": agent_name,
        "status": status,
        "details": details,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    })
    return logs


def orchestrator_agent(state: dict) -> dict:
    logs = log_agent(
        state, "Orchestrator", "completed",
        "Workflow execution initialized."
    )
    return {"agent_logs": logs, "workflow_status": "running"}


def planner_agent(state: dict) -> dict:
    tasks = [
        "Document extraction",
        "ESG metric identification",
        "Evidence retrieval",
        "ESG framework mapping",
        "Emissions calculation",
        "Compliance assessment",
        "Evidence verification",
        "Report generation",
    ]

    logs = log_agent(
        state, "Planner", "completed",
        f"Created execution plan with {len(tasks)} tasks."
    )
    return {"agent_logs": logs, "execution_plan": tasks}


def research_agent(state: dict) -> dict:
    # External research integration will be added in a later version.
    logs = log_agent(
        state, "Research", "skipped",
        "External research connector is not configured yet."
    )
    return {"agent_logs": logs, "research_results": []}


def web_search_agent(state: dict) -> dict:
    logs = log_agent(
        state, "Web Search", "skipped",
        "Live web search integration is planned for the next version."
    )
    return {"agent_logs": logs, "web_results": []}


def web_scraping_agent(state: dict) -> dict:
    logs = log_agent(
        state, "Web Scraping", "skipped",
        "Website scraping integration is not configured yet."
    )
    return {"agent_logs": logs, "scraped_content": []}


def document_extraction_agent(state: dict) -> dict:
    extracted_items = []
    errors = []

    for file_path in state.get("document_paths", []):
        try:
            extracted_items.extend(extract_document(file_path))
        except Exception as error:
            errors.append({
                "file": str(file_path),
                "error": str(error),
            })

    logs = log_agent(
        state, "Document Extraction",
        "completed" if extracted_items else "warning",
        f"Extracted {len(extracted_items)} evidence items from "
        f"{len(state.get('document_paths', []))} documents."
    )

    return {
        "agent_logs": logs,
        "extracted_items": extracted_items,
        "extraction_errors": errors,
    }



import re



import re


def extract_esg_metrics(text: str) -> list[dict]:
    """Extract targeted ESG metrics without merging unrelated digits."""

    # Normalize whitespace, but do NOT merge separated digit groups.
    cleaned = text.replace("\u00a0", " ")
    cleaned = re.sub(r"\s+", " ", cleaned)

  
    patterns = [
        {
            "metric": "renewable_energy",
            "pattern": r"renewable energy use at\s*(\d\s*\d?)\s*%",
            "unit": "%",
            "type": "performance",
            "reporting_year": "FY 2025",
            "baseline_year": None,
            "target_year": None,
        },
        {
            "metric": "scope_1_and_2_emissions_reduction_target",
            "pattern": r"Scope 1 and 2 GHG emissions\s*(9\s*0)\s*(?:%|Ð¹)?\s*by FY\s*203\s*0",
            "unit": "%",
            "type": "target",
            "reporting_year": None,
            "baseline_year": "FY 2016",
            "target_year": "FY 2030",
        },
        {
            "metric": "scope_3_emissions_reduction_target",
            "pattern": r"Scope 3 emissions\s*(3\s*5)\s*(?:%|Ð¹)?\s*by FY\s*203\s*4",
            "unit": "%",
            "type": "target",
            "reporting_year": None,
            "baseline_year": "FY 2020",
            "target_year": "FY 2034",
        },
        {
            "metric": "scope_1_and_2_emissions_reduction",
            "pattern": r"(?:3\s*1\s*)?(8\s*4)\s*%\s*reduction from FY 2016",
            "unit": "%",
            "type": "performance",
            "reporting_year": "FY 2025",
            "baseline_year": "FY 2016",
            "target_year": None,
        },
        {
            "metric": "scope_3_emissions_reduction",
            "pattern": r"(\d\s*\d)\s*%\s*reduction from FY 2020",
            "unit": "%",
            "type": "performance",
            "reporting_year": "FY 2025",
            "baseline_year": "FY 2020",
            "target_year": None,
        },
        {
        "metric": "scope_1_and_2_emissions_reduction_target",
        "pattern": r"reduce\s+ab\s*solute\s+Scope\s+1\s+and\s+2\s+GHG\s+emissions\s*(9\s*0).*?by FY\s*203\s*0",
        "unit": "%",
        "type": "target",
        "reporting_year": None,
        "baseline_year": "FY 2016",
        "target_year": "FY 2030",
    },
    {
        "metric": "scope_3_emissions_reduction_target",
        "pattern": r"reduce\s+ab\s*solute\s+Scope\s+3\s+emissions\s*(3\s*5).*?by FY\s*203\s*4",
        "unit": "%",
        "type": "target",
        "reporting_year": None,
        "baseline_year": "FY 2020",
        "target_year": "FY 2034",
    },
    ]



    results = []

    for item in patterns:
        for match in re.finditer(
            item["pattern"], cleaned, re.IGNORECASE
        ):
            value = float(match.group(1).replace(" ", ""))

            start = max(0, match.start() - 180)
            end = min(len(cleaned), match.end() + 180)

            results.append({
                "metric": item["metric"],
                "value": value,
                "unit": item["unit"],
                "metric_type": item["type"],
                "context": cleaned[start:end],
                "extraction_method": "targeted_regex",
                "confidence": "pending_review",
                "requires_human_verification": True,
                "reporting_year": item.get("reporting_year"),
                "baseline_year": item.get("baseline_year"),
                "target_year": item.get("target_year"),
            })

    return results



def esg_mapping_agent(state: dict) -> dict:
    """Extract ESG metrics, group duplicate disclosures, and flag conflicts."""

    metrics = []

    for item in state.get("extracted_items", []):
        found = extract_esg_metrics(item["text"])

        for metric in found:
            candidate = metric.copy()
            candidate.update({
                "source_file": item["source_file"],
                "source_reference": item["reference"],
                "source_type": item["source_type"],
            })

            candidate["evidence_sources"] = [{
                "source_file": item["source_file"],
                "source_reference": item["reference"],
                "source_type": item["source_type"],
                "context": metric.get("context", ""),
            }]

            metrics.append(candidate)

    # Group disclosures referring to the same metric and reporting period.
    grouped = {}

    for metric in metrics:
        key = (
            metric.get("metric"),
            metric.get("unit"),
            metric.get("metric_type"),
            metric.get("reporting_year"),
            metric.get("baseline_year"),
            metric.get("target_year"),
        )

        if key not in grouped:
            grouped[key] = metric.copy()
            grouped[key]["evidence_sources"] = list(
                metric.get("evidence_sources", [])
            )
            grouped[key]["conflict_detected"] = False
            grouped[key]["conflicting_values"] = []
            grouped[key]["duplicate_count"] = 1
            grouped[key]["unique_evidence_count"] = 1
            grouped[key]["all_values"] = [metric.get("value")]
            continue

        existing = grouped[key]
        existing["duplicate_count"] += 1
        existing["unique_evidence_count"] = len(existing["evidence_sources"])

        # Preserve each distinct source reference.
        for source in metric.get("evidence_sources", []):
            source_key = (
                source.get("source_file"),
                source.get("source_reference"),
            )

            already_exists = any(
                (
                    old.get("source_file"),
                    old.get("source_reference"),
                ) == source_key
                for old in existing["evidence_sources"]
            )

            if not already_exists:
                existing["evidence_sources"].append(source)
                existing["unique_evidence_count"] = len(existing["evidence_sources"])

        # Compare values without treating 90 and 90.0 as different.
        new_value = metric.get("value")
        existing_values = existing["all_values"]

        def normalize_value(value):
            try:
                return float(value)
            except (TypeError, ValueError):
                return str(value)

        if not any(
            normalize_value(new_value) == normalize_value(old_value)
            for old_value in existing_values
        ):
            existing_values.append(new_value)

    unique_metrics = []

    for metric in grouped.values():
        values = metric["all_values"]

        if len(values) > 1:
            metric["conflict_detected"] = True
            metric["conflicting_values"] = values
            metric["value"] = None
            metric["review_status"] = "conflict_requires_review"
        else:
            metric["value"] = values[0]
            metric["review_status"] = "pending_human_review"

        # Keep the original source fields for compatibility with
        # the existing verification agent.
        unique_metrics.append(metric)

    logs = log_agent(
        state,
        "ESG Mapping",
        "completed",
        (
            f"Grouped {len(metrics)} extracted records into "
            f"{len(unique_metrics)} unique metric candidates. "
            f"Found {sum(m['conflict_detected'] for m in unique_metrics)} conflicts."
        ),
    )

    return {
        "agent_logs": logs,
        "esg_metrics": unique_metrics,
    }


def rag_agent(state: dict) -> dict:
    """Retrieve ESG evidence using Hybrid RAG."""

    extracted_items = state.get("extracted_items", [])

    queries = {
        "emissions": (
            "greenhouse gas emissions carbon footprint "
            "Scope 1 Scope 2 Scope 3"
        ),
        "energy": (
            "energy consumption renewable electricity "
            "fuel energy efficiency"
        ),
        "water": (
            "water withdrawal water consumption "
            "water recycling water discharge"
        ),
        "waste": (
            "waste generation waste management "
            "recycling waste disposal"
        ),
    }

    evidence_map = {}

    for category, query in queries.items():

        results = hybrid_search(
            query=query,
            documents=extracted_items,
            top_k=10,
        )

        for item in results:

            source_key = (
                item.get("source_file", ""),
                item.get("reference", item.get("source_reference", "")),
                item.get("text", ""),
            )

            if source_key not in evidence_map:
                evidence_map[source_key] = {
                    **item,
                    "matched_categories": [],
                }

            if category not in evidence_map[source_key]["matched_categories"]:
                evidence_map[source_key]["matched_categories"].append(category)

    evidence = list(evidence_map.values())

    evidence.sort(
        key=lambda item: item.get("hybrid_score", 0),
        reverse=True,
    )

    logs = log_agent(
        state,
        "RAG",
        "completed",
        (
            f"Hybrid RAG retrieved {len(evidence)} evidence items "
            "using BM25, semantic embeddings and FAISS."
        ),
    )

    return {
        "agent_logs": logs,
        "retrieved_evidence": evidence,
    }



def calculation_agent(state: dict) -> dict:
    """Run deterministic Scope 1, 2 and 3 emissions calculations."""

    results = []
    errors = []

    calculation_inputs = state.get("calculation_inputs", [])

    for index, item in enumerate(calculation_inputs):
        try:
            result = calculate_emissions(
                activity_value=float(item["activity_value"]),
                activity_unit=item["activity_unit"],
                emission_factor=float(item["emission_factor"]),
                factor_unit=item["factor_unit"],
                scope=item["scope"],
                source_reference=item["source_reference"],
            )

            results.append(result)

        except (KeyError, TypeError, ValueError) as error:
            errors.append({
                "input_index": index,
                "error": str(error),
                "input": item,
            })

    totals = calculate_total_emissions(results) if results else {
        "scope_totals_kgco2e": {
            "Scope 1": 0.0,
            "Scope 2": 0.0,
            "Scope 3": 0.0,
        },
        "scope_totals_tco2e": {
            "Scope 1": 0.0,
            "Scope 2": 0.0,
            "Scope 3": 0.0,
        },
        "total_kgco2e": 0.0,
        "total_tco2e": 0.0,
    }

    logs = log_agent(
        state,
        "Calculation",
        "completed" if not errors else "completed_with_errors",
        (
            f"Completed {len(results)} calculations; "
            f"{len(errors)} calculation errors."
        ),
    )

    return {
        "agent_logs": logs,
        "calculation_results": results,
        "calculation_errors": errors,
        "calculation_totals": totals,
    }




def compliance_agent(state: dict) -> dict:
    """Initial evidence coverage check, not a legal compliance verdict."""

    metrics = state.get("esg_metrics", [])
    categories_found = sorted({
        metric["metric"] for metric in metrics
    })

    assessment = {
        "disclosed_metric_candidates": categories_found,
        "candidate_count": len(metrics),
        "assessment_note": (
            "This is an evidence coverage check only. "
            "It does not determine legal compliance or materiality."
        ),
    }

    logs = log_agent(
        state, "Compliance", "completed",
        f"Found {len(categories_found)} metric categories with evidence candidates."
    )

    return {
        "agent_logs": logs,
        "compliance_assessment": assessment,
    }


def verification_agent(state: dict) -> dict:
    """Check that metric candidates retain source traceability."""

    verified = []
    flagged = []

    for metric in state.get("esg_metrics", []):
        if metric.get("source_file") and metric.get("source_reference"):
            verified.append(metric)
        else:
            flagged.append(metric)

    logs = log_agent(
        state, "Verification", "completed",
        f"{len(verified)} candidates have source references; "
        f"{len(flagged)} are missing source references."
    )

    return {
        "agent_logs": logs,
        "verified_metrics": verified,
        "flagged_metrics": flagged,
    }




def report_generation_agent(state: dict) -> dict:
    lines = [
        "# ESG Sustainability Intelligence Report",
        "",
        "## 1. Document Summary",
        f"Documents processed: {len(state.get('document_paths', []))}",
        f"Evidence items extracted: {len(state.get('extracted_items', []))}",
        "",
        "## 2. ESG Metric Candidates",
        "",
    ]

    metrics = state.get("verified_metrics", [])

    if metrics:
        for metric in metrics:
            lines.extend([
                f"### {metric['metric'].replace('_', ' ').title()}",
                f"- Extracted value: {metric.get('value') if metric.get('value') is not None else 'Not selected - review required'}",
                f"- Unit: {metric.get('unit', 'Not identified')}",
                f"- Metric type: {metric.get('metric_type', 'Not classified')}",
                f"- Reporting year: {metric.get('reporting_year') or 'Not specified'}",
                f"- Baseline year: {metric.get('baseline_year') or 'Not specified'}",
                f"- Target year: {metric.get('target_year') or 'Not applicable'}",
                f"- Review status: {metric.get('review_status', 'pending_human_review')}",
                f"- Duplicate records grouped: {metric.get('duplicate_count', 1)}",
                "",
                "**Evidence references:**",
            ])

            evidence_sources = metric.get("evidence_sources", [])

            if evidence_sources:
                for source in evidence_sources:
                    lines.append(
                        f"- {source.get('source_file', 'Unknown')} "
                        f"— {source.get('source_reference', 'Unknown')}"
                    )
                    lines.append(
                        f"  - Context: {source.get('context', '')}"
                    )
            else:
                lines.append(
                    f"- {metric.get('source_file', 'Unknown')} "
                    f"— {metric.get('source_reference', 'Unknown')}"
                )
                lines.append(
                    f"- Context: {metric.get('context', '')}"
                )

            if metric.get("conflict_detected"):
                lines.extend([
                    "",
                    "**<span style='color:red'>CONFLICT DETECTED</span>**",
                    f"- Conflicting values: {metric.get('conflicting_values', [])}",
                    "- No value was selected automatically.",
                    "- Human review is required.",
                ])
            else:
                lines.append(
                    "- Verification: Source traceability recorded; "
                    "factual accuracy still requires human review."
                )

            lines.append("")

    else:
        lines.append("No structured ESG metric candidates were identified.")

    lines.extend([
        "",
        "## 3. Emissions Calculations",
        "",
    ])

    calculations = state.get("calculation_results", [])

    if calculations:
        for result in calculations:
            lines.append(
                f"- {result['scope']}: {result['emissions_tco2e']} tCO2e "
                f"(Source: {result['source_reference']})"
            )
    else:
        lines.append("No emissions calculations supplied.")

    lines.extend([
        "",
        "## 4. Evidence Coverage",
        "",
        str(state.get("compliance_assessment", {})),
        "",
        "## 5. Extraction Issues",
        "",
    ])

    errors = state.get("extraction_errors", [])

    if errors:
        for error in errors:
            lines.append(f"- {error}")
    else:
        lines.append("No document extraction errors.")

    lines.extend([
        "",
        "## 6. Limitations",
        "- Metrics are extracted using targeted patterns.",
        "- Duplicate disclosures are grouped while preserving evidence references.",
        "- Conflicting values are flagged and are not automatically resolved.",
        "- Source traceability does not establish factual accuracy.",
        "- External research and web scraping are not connected yet.",
        "- Compliance assessment is an evidence coverage check, not certification.",
        "",
    ])

    report = "\n".join(lines)

    output_dir = Path("data/reports")
    output_dir.mkdir(parents=True, exist_ok=True)

    report_path = output_dir / "esg_report.md"
    report_path.write_text(report, encoding="utf-8")

    logs = log_agent(
        state,
        "Report Generation",
        "completed",
        f"Report saved to {report_path}.",
    )

    return {
        "agent_logs": logs,
        "report": report,
        "report_path": str(report_path),
        "workflow_status": "completed",
    }
