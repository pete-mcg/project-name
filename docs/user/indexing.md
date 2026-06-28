---
title: Indexing
---

# Indexing

Indexing scans configured folders, loads supported documents, splits them into chunks, embeds those chunks with the local embedding model, and stores them in ChromaDB.

Start indexing from Settings after adding at least one folder. The UI shows current run status and document counts.

The indexing flow is resumable at the application level: successful prior vectors remain queryable while a later run is in progress. If no successful indexing run exists yet, chat may be blocked until content is queryable.

## When to reindex

Reindex after adding, removing, or editing source documents. The current implementation treats indexing as an explicit user action rather than a file watcher.
