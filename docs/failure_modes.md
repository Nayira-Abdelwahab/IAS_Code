# Failure Modes

This document lists what can go wrong in StudyMate, how the system reacts, and how to check it.
"Automated" means a test exists in `tests/test_new_tools.py`. "Manual" means it must be checked by running the application.
Update the last column with your own results before submitting.

## 1. Tool input and output

| # | Failure | Cause | System reaction | Check |
|---|---|---|---|---|
| 1 | Invalid tool input | Out-of-range numbers (0 lectures, 30 hours per day), wrong date format, unknown weekday, question shorter than 3 characters | Pydantic validation rejects it. The MCP server returns `Error in <tool>: ...` to the agent, which can correct the input or ask the student | Automated |
| 2 | Exam date in the past or today | Student gives an old date | `calculate_days_until_exam` returns an error that includes today's date; the agent asks for a future date | Automated |
| 3 | Exam too far away | More than 365 days | Error message (the planner supports at most 365 days) | Automated |
| 4 | No study days left | All remaining days are excluded weekdays | Error message | Manual |
| 5 | Wrong calculation result | Bug in a tool | Output models verify the totals (scheduled hours must match available hours), so inconsistent plans raise a validation error instead of reaching the student | Automated |
| 6 | Unknown lecture name | Student or model uses a wrong file name | The search tool returns the error and tells the agent to call `list_available_lectures_mcp` | Manual |
| 7 | Tool crashes | Unexpected exception in a tool | Caught by the MCP server runner, logged in `mcp_debug.log`, returned as an error message | Manual |

## 2. Retrieval (RAG)

| # | Failure | Cause | System reaction | Check |
|---|---|---|---|---|
| 8 | Question not covered by the lectures | Topic is not in the documents | Vector search always returns the k nearest chunks. If `RAG_MAX_DISTANCE` is set, chunks that are too far are dropped and the tool answers "No relevant information". Without the threshold the agent may receive unrelated chunks | Manual (calibrate the threshold) |
| 9 | Wrong or weak retrieval | Chunk boundaries, vocabulary mismatch, small embedding model | Top-3 chunks may miss the best passage. Mitigated by chunk overlap and by letting the student name a specific lecture | Manual |
| 10 | Image-only (scanned) PDF | No extractable text | Pages with fewer than 20 characters are dropped during cleaning (a message with the number of dropped pages is printed). Those pages cannot be searched | Manual |
| 11 | Corrupted PDF | Broken file | The loader skips the file, prints its name and loads the rest | Manual |
| 12 | Empty or missing knowledge base | `chroma_db` not built or documents folder missing | The search tool returns `Study material search failed: ...` and the agent explains the problem | Manual |
| 13 | Duplicate chunks | Rebuilding the database without deleting the old collection | `create_vector_store()` deletes the old collection first | Manual |
| 14 | Non-English lectures | The default embedding model is English only | Retrieval quality drops. Set `EMBEDDING_MODEL` to a multilingual model and rebuild `chroma_db` | Manual |

## 3. Agent and model

| # | Failure | Cause | System reaction | Check |
|---|---|---|---|---|
| 15 | Endless tool loop | Model keeps calling tools | `recursion_limit` = `MAX_ITERATIONS` (10). When reached, the student gets a message asking for a simpler question | Manual |
| 16 | Hallucinated lecture content | Model answers from general knowledge | The prompt forces a search before answering lecture questions and forbids inventing facts. A model can still ignore this; verify the answer against the shown sources | Manual |
| 17 | Missing or wrong citation | Model forgets the *Sources* section | The UI shows the `sources` extracted from the real tool result, independent of the model's text | Manual |
| 18 | Model/API error | Rate limit, quota, network, invalid key | Caught in `agent.py`; the student sees a short explanation (busy service, credentials problem or generic error) and the technical error is added to the visible steps | Manual |
| 19 | Empty model answer | Model returns no text | The agent replies "I could not generate an answer. Please rephrase your question." | Manual |
| 20 | Empty user message | Student sends only spaces | Returns "Please enter a message." without calling the model | Manual |
| 21 | Wrong date interpretation | "20 January" without a year | The prompt gives today's date and asks the agent to use the next upcoming date; the student should confirm the date in the answer | Manual |
| 22 | Prompt injection through documents | Text inside a PDF tries to give commands | The prompt tells the agent to treat retrieved text as study material, not instructions. This reduces but does not remove the risk | Manual |

## 4. MCP and infrastructure

| # | Failure | Cause | System reaction | Check |
|---|---|---|---|---|
| 23 | MCP server does not start | Missing package, wrong working directory, import error | The agent request fails with a friendly error; details are in `mcp_debug.log` | Manual |
| 24 | Slow answers | The MCP server is started and the embedding model loaded for every request | Works but adds seconds of latency per question (see `limitations.md`) | Manual |
| 25 | Embedding model not cached | First run on a new computer | The model is downloaded once; without internet the server cannot start | Manual |
| 26 | Missing API key | `.env` not created | The application stops at startup with a clear message: `GOOGLE_API_KEY was not found in the .env file` | Manual |

## 5. Suggested evaluation scenarios

Run these before the demo and note the result of each in the report:

1. Question that is answered in one lecture, with and without naming the lecture.
2. Question that is not in any lecture (checks #8 and #16).
3. Follow-up question that depends on the previous answer (memory).
4. Study plan from an exam date with excluded weekdays (multi-tool chain).
5. Study plan with a past exam date (#2).
6. Invalid numbers, such as 30 hours per day (#1).
7. Wrong lecture file name (#6).
8. Very broad request that may need many steps (#15).
9. Stop the internet or use a wrong API key (#18).