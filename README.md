

## 🚀 Live Application

**Access the deployed ESG Sustainability Intelligence Platform:**

🌐 [Launch ESG Sustainability Intelligence Platform](https://esg-sustainability-intelligence.streamlit.app/)

The platform provides an interactive dashboard for ESG document analysis, metric extraction, hybrid RAG-based evidence retrieval, emissions calculations, compliance assessment, questionnaire assistance, and report generation.

**Deployment:** Streamlit Community Cloud

\# ESG Sustainability Intelligence Platform



\### Autonomous Multi-Agent AI for ESG Reporting and Sustainability Intelligence



An AI-powered platform designed to automate ESG document analysis, sustainability metric extraction, evidence retrieval, emissions calculations, compliance assessment, and report generation.



\## Project Overview



The ESG Sustainability Intelligence Platform processes sustainability documents and extracts structured Environmental, Social, and Governance (ESG) information using a multi-agent architecture.



The platform combines document intelligence, hybrid Retrieval-Augmented Generation (RAG), deterministic calculations, compliance checks, and human-in-the-loop verification.



\## Key Features



\- \*\*Multi-Agent Architecture:\*\* Specialized agents for planning, extraction, mapping, retrieval, calculation, compliance, verification, and reporting.

\- \*\*Document Intelligence:\*\* Extracts information from PDF, Excel, and Word documents.

\- \*\*Hybrid RAG:\*\* Combines semantic search using FAISS with keyword retrieval using BM25.

\- \*\*ESG Metric Extraction:\*\* Identifies sustainability indicators and supporting evidence.

\- \*\*Emissions Calculations:\*\* Supports validated greenhouse gas calculations with unit and scope checks.

\- \*\*Compliance Assessment:\*\* Organizes extracted metrics for ESG disclosure review.

\- \*\*Conflict Detection:\*\* Identifies conflicting metric candidates for human review.

\- \*\*Questionnaire Automation:\*\* Retrieves relevant evidence and generates draft questionnaire answers.

\- \*\*Evidence Traceability:\*\* Retains document and page references.

\- \*\*Interactive Dashboard:\*\* Provides ESG overview, questionnaire review, emissions, evidence exploration, and reports.



\## Technology Stack



| Component | Technology |

|---|---|

| Programming Language | Python |

| Dashboard | Streamlit |

| Backend API | FastAPI |

| Agent Workflow | LangGraph |

| Semantic Retrieval | Sentence Transformers |

| Vector Search | FAISS |

| Keyword Search | BM25 |

| Data Processing | Pandas |

| Document Extraction | PyMuPDF, OpenPyXL, python-docx |

| Testing | Pytest |



\## Project Structure



```text

ESG-INTELLIGENCE-PLATFORM/

│

├── agents/

│   ├── all\_agents.py

│   └── workflow.py

│

├── backend/

│   └── main.py

│

├── calculations/

│   └── emissions.py

│

├── dashboard/

│   └── app.py

│

├── database/

│   └── db.py

│

├── evaluation/

│   └── metrics.py

│

├── extraction/

│   └── document\_parser.py

│

├── questionnaire/

│   ├── answer\_extractor.py

│   ├── evidence\_classifier.py

│   └── questionnaire\_engine.py

│

├── rag/

│   └── retrieval.py

│

├── data/

│   ├── demo/

│   ├── questionnaires/

│   └── reports/

│

├── tests/

│

├── requirements.txt

├── pytest.ini

└── README.md

```



\## Installation



\### 1. Clone the repository



```bash

git clone https://github.com/YOUR\_USERNAME/ESG-Sustainability-Intelligence-Platform.git

cd ESG-Sustainability-Intelligence-Platform

```



\### 2. Create a virtual environment



```bash

python -m venv venv

```



\### 3. Activate the environment



Windows PowerShell:



```powershell

.\\venv\\Scripts\\Activate.ps1

```



\### 4. Install dependencies



```bash

pip install -r requirements.txt

```



\## Running the Application



Start the Streamlit dashboard:



```bash

streamlit run dashboard/app.py

```



Open the local dashboard:



```text

http://localhost:8501

```



\## Running ESG Analysis



1\. Open the Document Upload tab.

2\. Upload a supported sustainability report.

3\. Select Run ESG Analysis.

4\. Review extracted ESG candidates and supporting evidence.

5\. Inspect emissions and compliance results.

6\. Review generated reports.



The repository also contains a previously validated TCS Annual Report 2025 demonstration dataset in `data/demo/`. Demo figures are illustrative of the dashboard workflow and are marked as requiring human review. They are not newly generated live analysis results.



\## Testing



Run the test suite:



```bash

pytest -v

```



\## Human-in-the-Loop Review



Machine-extracted ESG metrics are not automatically approved for external disclosure. Extracted values require human verification, and conflicting evidence must be reviewed before reporting.



## 🚀 Live Application

**Access the deployed ESG Sustainability Intelligence Platform:**

🌐 [Launch ESG Sustainability Intelligence Platform](https://esg-sustainability-intelligence.streamlit.app/)

The platform provides an interactive dashboard for ESG document analysis, metric extraction, hybrid RAG-based evidence retrieval, emissions calculations, compliance assessment, questionnaire assistance, and report generation.

**Deployment:** Streamlit Community Cloud

\## Current Scope and Limitations



\- Some research and web-related agents may be skipped if their integrations are not configured.

\- Document extraction currently focuses on supported digital document content.

\- OCR for scanned documents may require additional integration.

\- Compliance outputs should be treated as review assistance, not formal certification.

\- Emissions calculations depend on validated activity data and emission factors.



\## Future Enhancements



\- Expanded GRI, BRSR, IFRS S1/S2, and ESRS mapping.

\- OCR support for scanned sustainability reports.

\- Persistent approval and audit history.

\- Expanded emissions factor registry.

\- Additional automated compliance validation.

\- Production deployment and authentication.



\## Disclaimer



This project is developed as an ESG sustainability intelligence demonstration. Extracted metrics and generated outputs require expert review before regulatory, investment, or public disclosure.



\---

\*\*ESG Sustainability Intelligence Platform\*\*



