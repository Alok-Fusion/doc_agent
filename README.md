# Autonomous Document Agent 🤖📄

An advanced, autonomous AI agent that understands user requests, designs structured outline plans, allows interactive human-in-the-loop review, executes research and drafting steps, runs self-reflection revision loops, and builds publication-ready Microsoft Word (`.docx`) documents.

Built with **FastAPI**, **Groq SDK** (Llama 3.3 70B for blazing-fast inference), and **python-docx**.

---

## 🚀 Key Features

* **Human-in-the-Loop 2-Stage Workflow**: 
  * **Phase 1 (Planning)**: The agent analyzes the user's request and decomposes it into concrete tasks, explicit scope assumptions, and target document headings.
  * **Interactive Edit**: The user can review, modify the proposed document title, add/remove assumptions, rearrange tasks (re-assigning tools or sections), and write custom review feedback (e.g. *focus heavily on IAM roles and KMS encryption*).
  * **Phase 2 (Execution)**: The agent runs the approved plan incorporating the user's focus feedback.
* **Structured Markdown Table Rendering**: Automatically parses LLM-generated table blocks into fully formatted Word tables styled with:
  * Dark Navy (`1B3A5C`) headers with bold white text.
  * Alternating row shading (`F2F2F2`) zebra-striping.
  * Smart alignment (automatic right-alignment for numbers, monetary values, and timelines; left-alignment for descriptions).
* **Self-Reflection & Revision Engine**: Evaluates content quality (scores 1-10) against user guidelines and re-generates weak sections autonomously before compiling the final document.
* **Clean Title-Based Filenames**: Sanitizes user titles to create neat, recognizable names (e.g., `Survival_Pivot_Plan_for_SaaS_Startup.docx`) instead of generic random hashes.

---

## ⚙️ Architecture

```mermaid
graph TD
    A["POST /agent/plan"] -->|Phase 1| B["Agent Planner"]
    B -->|Return outline proposal| C["Web UI: Interactive Review & Edit"]
    C -->|User edits title/tasks/feedback| D["POST /agent/execute"]
    D -->|Phase 2| E["Agent Executor"]
    E -->|1. Mock Research tool context| F["Drafting & Writing Sections"]
    F --> G["Reflector Critic Loop"]
    G -->|If Score < 7 / max 2 retries| H["Improve weak sections"]
    H --> G
    G -->|Approved| I["Document Builder (.docx)"]
    I -->|Zebra Tables & Cover Page| J["Save with title-based filename"]
    J --> K["Download ready"]
```

---

## 🛠️ Quick Start

### 1. Install Dependencies
Ensure you have Python 3.10+ installed, then set up the virtual environment:
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file in the root directory:
```bash
cp .env.example .env
```
Open `.env` and configure your API key:
```env
GROQ_API_KEY=your_groq_api_key_here
```
*(Get a free API key at [console.groq.com](https://console.groq.com/))*

### 3. Run FastAPI App
```bash
.\venv\Scripts\python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
Open **`http://localhost:8000`** in your browser to interact with the visual dashboard.

---

## 📡 API Endpoints

* **`POST /agent/plan`**: Takes a natural language request and outputs a `PlanResult` (document type, title, assumptions list, task list).
* **`POST /agent/execute`**: Takes the edited plan and custom user comments, executes tasks, runs the reflection cycle, compiles the document, and returns execution logs and download URLs.
* **`GET /documents/{filename}`**: Securely downloads a generated `.docx` file from the outputs directory.
* **`GET /health`**: Returns configuration settings, current model, and storage directory path.

---

## 📂 Project Directory Structure

```
├── main.py                 # FastAPI application & API endpoints
├── config.py               # Settings and configuration using Pydantic Settings
├── requirements.txt        # Dependencies (fastapi, python-docx, groq, etc.)
├── LICENSE                 # MIT License file
├── .gitignore              # Ignores venv, secrets, outputs, and caching
├── agent/
│   ├── orchestrator.py     # Main coordinator for planning, execution, and reflection
│   ├── planner.py          # LLM agent for request analysis & task decomposition
│   ├── executor.py         # Subsystem dispatching tasks to research or generation
│   └── reflector.py        # Critic/quality reviewer scoring and suggesting improvements
├── tools/
│   ├── docgen.py           # Word XML renderer (styling, margins, page numbers, shaded tables)
│   └── research.py         # Mock research data mapping domains to contextual insights
├── llm/
│   └── client.py           # Groq client wrapper with retries and JSON extractor helpers
├── models/
│   └── schemas.py          # Pydantic schema validation structures
└── outputs/                # Local directory where generated documents are saved
```

---

## 🛡️ License

This project is licensed under the [MIT License](LICENSE).
