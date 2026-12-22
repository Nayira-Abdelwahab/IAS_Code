<div align="center">

# 📚 Smart Study Assistant

**An AI-powered study assistant that answers questions from your lectures,
calculates your study time, and builds your daily study plan.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![LangChain](https://img.shields.io/badge/LangChain-Agent-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://www.langchain.com/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-LLM-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![MCP](https://img.shields.io/badge/MCP-FastMCP-000000?style=for-the-badge)](https://modelcontextprotocol.io/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG-FF6B35?style=for-the-badge)](https://www.trychroma.com/)

[Setup](#setup) •
[The Project](#the-project) •
[Features](#features) •
[Architecture](#architecture) •
[Tools](#tools) •
[Project Structure](#project-structure) •
[Usage](#usage)

</div>

---

## Setup

### Prerequisites

| Requirement | Details |
| --- | --- |
| Python | 3.10 or newer |
| API key | A Google Gemini API key |

### 1. Clone the repository

```powershell
git clone https://github.com/Nayira-Abdelwahab/IAS_Code.git Smart-Study-Assistant
cd Smart-Study-Assistant
```

### 2. Create and activate a virtual environment

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

<details>
<summary>macOS / Linux</summary>

```bash
python3 -m venv .venv
source .venv/bin/activate
```

</details>

### 3. Install the dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure the environment

Create a file named `.env` in the project root:

```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

| Variable | Required | Default | Description |
| --- | :---: | --- | --- |
| `GOOGLE_API_KEY` | ✅ | — | Google Gemini API key |
| `GEMINI_MODEL` | — | `gemini-3.5-flash-lite` | Gemini model used by the agent |
| `EMBEDDING_MODEL` | — | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model for the lectures |
| `RAG_MAX_DISTANCE` | — | — | Optional relevance threshold for search results |

### 5. Build the knowledge base

```powershell
python setup_kb.py
```

This loads the lectures in `knowledge_base/documents`, splits them into
chunks, embeds them, and stores them in ChromaDB
(`knowledge_base/chroma_db`).

### 6. Run the application

```powershell
streamlit run ui/app.py
```

Then open the local address Streamlit prints, usually
**<http://localhost:8501>**.

---

## The Project

**Smart Study Assistant** helps university students study from their own
lecture material. The student uploads lecture PDFs and asks questions in a
chat interface; the assistant searches the lectures and answers from their
content, citing the **source file and page number** for every answer.

Beyond lecture Q&A, the assistant plans the student's time: it calculates
the total available study hours, counts the study days left until an exam
date, and generates a **daily study plan** that distributes the lectures
across the available days with dedicated revision time.

The system is built as an autonomous agent. A LangChain agent powered by
Google Gemini receives the student's goal, decides which tools it needs,
calls them through an **MCP server**, observes the results, and repeats
until it can give the final answer — with every step visible in the UI.

### Features

| Feature | Description |
| --- | --- |
| 💬 **Lecture Q&A** | Answers grounded in the uploaded lectures, with source + page citations |
| 📤 **Lecture upload** | Add PDF/TXT lectures from the sidebar, indexed automatically |
| 📖 **Lecture library** | List every lecture available in the knowledge base |
| 🧮 **Study-time calculator** | Total study hours from hours per day and number of days |
| 🗓️ **Exam countdown** | Study days left until the exam, with optional excluded weekdays |
| 📅 **Study planner** | Daily schedule with learning hours, revision hours, and per-lecture time |
| 🧠 **Conversation memory** | Follow-up questions keep the context of the chat session |
| 🔍 **Transparent agent** | Tools used, retrieved sources, steps, and timing shown per answer |

### Tech Stack

| Layer | Technology |
| --- | --- |
| Interface | Streamlit |
| Agent | LangChain |
| Language model | Google Gemini |
| Tool protocol | MCP (FastMCP, stdio transport) |
| Retrieval | RAG with ChromaDB |
| Embeddings | `all-MiniLM-L6-v2` (Sentence Transformers) |
| Validation | Pydantic |
| Documents | PyPDF |

### Architecture

<div align="center">

![Smart Study Assistant Architecture](docs/architecture.png)

</div>

**Request flow**

1. The student asks a question in the Streamlit UI.
2. The LangChain agent reasons about the goal and selects the next action.
3. Tool calls go through the MCP client to the FastMCP server.
4. Lecture questions are answered from ChromaDB: the question is embedded,
   the most relevant chunks are retrieved, and the answer cites the source
   file and page.
5. Calculation and planning tools validate their inputs and outputs with
   Pydantic models before returning results.
6. The agent observes each tool result and repeats until it can answer,
   then returns the answer with its sources, tools used, and steps.

**Knowledge-base flow**

```text
Lecture PDFs ──► Load + clean ──► Chunk (1000 / 200) ──► Embed ──► ChromaDB
```

### Tools

The agent works through five MCP tools:

| Tool | Description |
| --- | --- |
| `search_study_material` | Search the lectures and return the relevant chunks with source + page |
| `list_available_lectures` | List the lecture files in the knowledge base |
| `calculate_study_time` | Total study hours from hours per day and number of days |
| `calculate_days_until_exam` | Study days from today until the exam date |
| `create_study_plan` | Daily study schedule with learning and revision hours |

### Project Structure

```text
Smart-Study-Assistant/
├── ui/
│   └── app.py              # Streamlit chat UI + lecture upload
├── agent/
│   ├── agent.py            # LangChain agent and response handling
│   ├── prompts.py          # System prompt
│   └── memory.py           # Conversation memory
├── mcp_server/
│   ├── client.py           # MCP client
│   └── server.py           # FastMCP server
├── tools/
│   ├── study_search.py     # Lecture search tool
│   ├── list_lectures.py    # List lectures tool
│   ├── calculator.py       # Study time + days-until-exam tools
│   └── study_planner.py    # Study plan tool
├── rag/
│   ├── loader.py           # Load + clean lectures
│   ├── chunking.py         # Split lectures into chunks
│   ├── embeddings.py       # Embedding model
│   └── retriever.py        # ChromaDB store and search
├── knowledge_base/
│   └── documents/          # Lecture PDFs
├── schemas.py              # Pydantic validation models
├── setup_kb.py             # Build the knowledge base
├── check_chunks.py         # Inspect the document chunks
├── tests/                  # Tests
└── docs/                   # Project documents
```

### Usage

Ask the assistant in natural language:

> **"What is backpropagation in neural networks?"**
>
> The agent searches the lectures and answers with the source file and page.

> **"How many lectures do I have?"**
>
> The agent lists the lectures in the knowledge base.

> **"I study 3 hours a day for 10 days. How many hours is that?"**
>
> The agent calculates the total study time.

> **"My exam is on 2027-01-20, I study 3 hours a day except Fridays.
> Make me a plan."**
>
> The agent counts the study days until the exam, checks the number of
> lectures, and builds the daily study plan.

### Running the Tests

```powershell
pip install pytest
pytest tests/test_new_tools.py
```

---

<div align="center">

**Smart Study Assistant** — Streamlit • LangChain • Google Gemini • MCP • RAG

</div>
