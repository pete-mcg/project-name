# Product Summary

- **Problem:** Privacy-minded individuals with collections of personal documents (notes, PDFs, manuals, Word files) cannot easily ask natural-language questions across them without sending content to a cloud service.
- **Proposed Solution:** A **minimalist**, **lightweight**, fully-local RAG chatbot with a browser-based UI. The user points it at folders of their own documents; the app indexes them and answers questions using a locally-running open-source model, showing inline citations with source snippets so every answer is verifiable. Conversations are saved locally so they can be revisited.

# Identified Users

- **Privacy-minded individual** — a tech-comfortable but non-developer user who keeps personal documents on their own machine and wants offline, trustworthy Q&A over them without their content leaving the device.

# Data

- User Stories:
  - `plan/local-rag-chatbot/EPIC-001.json` — Document ingestion and indexing
  - `plan/local-rag-chatbot/EPIC-002.json` — Chat with documents (answers, streaming, citations, multi-turn)
  - `plan/local-rag-chatbot/EPIC-003.json` — Conversation history (persist, browse, delete)
  - `plan/local-rag-chatbot/EPIC-004.json` — Local model setup and empty states
- Interview Q/A: `plan/local-rag-chatbot/EPIC-001_interview.json` (consolidated across all epics)
