# TalentScout AI
**Anik Dhiman · Technical write-up**

### Architecture

I split the workflow into interpretation, clarification, planning, approval, search, analysis, broadening and reporting. A typed LangGraph state records the original request, answers, search budget, visited postings, evidence and execution events. Conditional edges make the two important decisions visible. The graph asks for missing context before searching and evaluates relevance before spending another search credit.

Gemini proposes related titles and calls a LangChain tool. Python accepts only arguments matching the plan and keeps credentials inside the HTTP client. The tool cannot visit arbitrary URLs. The graph increases the date window twice at most. Each result is normalized and deduplicated before classification.

### Human oversight

An ambiguous request triggers one to three targeted questions. The clarification node calls interrupt before any external search. The React dashboard receives a single-use token. The Python server keeps the graph and thread ID in memory. Command resumes that checkpoint with the answer, and interpretation runs again with the history. Two unresolved answers end the run. A second optional interrupt allows the recruiter to approve or cancel the search.

### Evidence and failure modes

Gemini reviews up to 20 ads per batch. The application verifies returned IDs and literal skill mentions. Python computes frequencies, recency, pay quartiles and confidence. Every finding carries supporting IDs. The model chooses a focus and drafts recruiter advice while the renderer inserts the measured values.

A rate limit preserves earlier pages and ends collection. Invalid structured output gets one retry. Missing pay and predicted pay never become salary recommendations. The main weaknesses are short descriptions, duplicate agency ads and the absence of candidate-side data. An ad count cannot show how many qualified candidates are available. A sparse sample receives a provisional outlook with an explicit warning.

### Next iteration

I would label a representative set of postings with recruiters and measure relevance and skill extraction errors. I would then calibrate the outlook against time-to-fill, add persistent per-user checkpoints and enforce a shared daily call budget before public deployment.
