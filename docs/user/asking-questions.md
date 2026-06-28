---
title: Asking questions
---

# Asking Questions

Open Chat and ask a natural-language question about your indexed documents.

The backend embeds the question, retrieves similar chunks from ChromaDB, builds a bounded prompt window, and streams the answer back to the browser. Token streaming lets you see the answer as the local model generates it.

If the documents do not contain enough relevant evidence, the app should say so instead of inventing an answer. Rephrase the question or add more source material when that happens.

The Stop button cancels an in-flight generation request. Already streamed text remains visible in the conversation.
