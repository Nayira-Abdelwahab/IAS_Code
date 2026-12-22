# Limitations

## 1. Retrieval and knowledge base

- **Text PDFs only.** Scanned or image-only pages are dropped during cleaning because there is no OCR.
- **Tables, formulas and figures** are extracted as plain text, so their structure and meaning can be lost.
- **English embedding model.** `all-MiniLM-L6-v2` is trained mainly on English. Arabic or mixed-language lectures need a multilingual model.
- **Input length of the embedding model.** The model reads about 256 tokens. A 1000-character chunk is close to that limit, so very dense text may be truncated when embedded.
- **Fixed k = 3.** A question that needs information from many places may not be fully covered.
- **No re-ranking and no hybrid (keyword) search.** Only vector similarity is used.
- **Relevance threshold needs tuning.** Without `RAG_MAX_DISTANCE`, vector search always returns something, even for out-of-scope questions. The right value depends on the documents.
- **Static knowledge base.** Adding a document requires rebuilding `chroma_db`; there is no automatic update.

## 2. Agent behaviour

- **The model can still hallucinate or ignore instructions.** The prompt and the visible sources reduce the risk but do not remove it. Answers should be checked against the cited pages.
- **Quality depends on the LLM.** A small, fast model (Flash-Lite class) can choose a wrong tool or skip a step on complex requests.
- **Iteration limit.** Requests that need more than 10 agent steps are stopped with a message.
- **Memory is short-term.** The conversation is remembered only inside the running session. It is lost when the application restarts, and there are no persistent student profiles.
- **Single LLM provider.** The code is written for Gemini through `langchain-google-genai`; the free tier can hit rate limits.
- **No automated answer-quality evaluation.** The tests check the tools and schemas, not whether the explanation is correct.

## 3. Study planner

- **Equal time per lecture.** The plan gives every lecture the same learning time. It does not consider lecture length, difficulty or the student's weak topics.
- **Revision is spread evenly every day.** It is not placed before the exam or after each block of lectures.
- **Hours per day are assumed constant.** Different hours on different days are not supported.
- **Day counting.** The days from today until the exam date are counted, and the exam day itself is not a study day. The supported range is 1–365 days.
- **Excluded days** are weekdays only, not specific dates (holidays).
- **No calendar integration.** The plan is text; it is not saved or sent anywhere.

## 4. Performance and architecture

- **A new MCP server process is started for every request**, and the embedding model is loaded each time, which adds latency. Keeping one MCP session open for the whole chat would remove this.
- **Single-user local application.** Streamlit runs one session per browser tab, with no authentication.
- **Local vector store.** ChromaDB runs in-process and is not designed for many users or very large collections.
- **Time is based on the computer's clock.** The date used for "days until the exam" comes from the machine running the application.

## 5. Safety

- **No side-effect tools.** All tools only read or calculate. If a writing tool is added later (for example saving the plan to a file), it must ask the student for confirmation first.
- **Prompt injection** through document text is only mitigated by the system prompt.
- **Data.** Only the provided course materials are used; no personal data is stored.

## 6. Out of scope (from the project proposal)

- External calendar integration
- User authentication
- Persistent student profiles
- Advanced features beyond lecture search, study-time calculation and exam-date-based planning