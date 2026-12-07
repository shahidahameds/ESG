
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from agents.all_agents import (
    orchestrator_agent,
    planner_agent,
    research_agent,
    web_search_agent,
    web_scraping_agent,
    document_extraction_agent,
    esg_mapping_agent,
    rag_agent,
    calculation_agent,
    compliance_agent,
    verification_agent,
    report_generation_agent,
)


class ESGState(TypedDict, total=False):
    document_paths: list[str]
    calculation_inputs: list[dict[str, Any]]
    agent_logs: list[dict[str, Any]]
    execution_plan: list[str]
    extracted_items: list[dict[str, Any]]
    extraction_errors: list[dict[str, Any]]
    research_results: list[dict[str, Any]]
    web_results: list[dict[str, Any]]
    scraped_content: list[dict[str, Any]]
    esg_metrics: list[dict[str, Any]]
    retrieved_evidence: list[dict[str, Any]]
    calculation_results: list[dict[str, Any]]
    calculation_errors: list[str]
    compliance_assessment: dict[str, Any]
    verified_metrics: list[dict[str, Any]]
    flagged_metrics: list[dict[str, Any]]
    report: str
    report_path: str
    workflow_status: str


def build_workflow():
    graph = StateGraph(ESGState)

    graph.add_node("orchestrator", orchestrator_agent)
    graph.add_node("planner", planner_agent)
    graph.add_node("research", research_agent)
    graph.add_node("web_search", web_search_agent)
    graph.add_node("web_scraping", web_scraping_agent)
    graph.add_node("document_extraction", document_extraction_agent)
    graph.add_node("esg_mapping", esg_mapping_agent)
    graph.add_node("rag", rag_agent)
    graph.add_node("calculation", calculation_agent)
    graph.add_node("compliance", compliance_agent)
    graph.add_node("verification", verification_agent)
    graph.add_node("report_generation", report_generation_agent)

    graph.add_edge(START, "orchestrator")
    graph.add_edge("orchestrator", "planner")
    graph.add_edge("planner", "research")
    graph.add_edge("research", "web_search")
    graph.add_edge("web_search", "web_scraping")
    graph.add_edge("web_scraping", "document_extraction")
    graph.add_edge("document_extraction", "esg_mapping")
    graph.add_edge("esg_mapping", "rag")
    graph.add_edge("rag", "calculation")
    graph.add_edge("calculation", "compliance")
    graph.add_edge("compliance", "verification")
    graph.add_edge("verification", "report_generation")
    graph.add_edge("report_generation", END)

    return graph.compile()


def run_esg_workflow(
    document_paths: list[str],
    calculation_inputs: list[dict[str, Any]] | None = None,
):
    workflow = build_workflow()

    initial_state: ESGState = {
        "document_paths": document_paths,
        "calculation_inputs": calculation_inputs or [],
        "agent_logs": [],
    }

    return workflow.invoke(initial_state)



if __name__ == "__main__":
    from pathlib import Path

    documents_folder = Path("data/documents")

    supported_extensions = {".pdf", ".xlsx", ".xlsm", ".docx"}

    document_paths = [
        str(file.resolve())
        for file in documents_folder.iterdir()
        if file.is_file()
        and file.suffix.lower() in supported_extensions
        and not file.name.startswith("ESG_Assignment_Task")
    ]

    if not document_paths:
        print("No company sustainability documents found!")
    else:
        print("Documents selected:")
        for path in document_paths:
            print("-", Path(path).name)

        result = run_esg_workflow(document_paths)

        print("\nWorkflow status:", result["workflow_status"])
        print("Documents processed:", len(document_paths))
        print("Extracted items:", len(result.get("extracted_items", [])))
        print("ESG candidates:", len(result.get("esg_metrics", [])))
        print("Verified candidates:", len(result.get("verified_metrics", [])))
        print("Report:", result.get("report_path"))

        print("\nAgent execution history:")
        for log in result.get("agent_logs", []):
            print(
                f"{log['agent']}: {log['status']} - {log['details']}"
            )
