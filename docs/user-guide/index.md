# User guide

Use this guide when you want to run local-rag and ask questions over your own documents.

The normal flow is:

1. Start the Docker Compose stack.
2. Point `DOCS_HOST_DIR` at a folder on your machine.
3. Add the mounted folder in Settings.
4. Run indexing.
5. Ask questions in Chat and inspect citations.

The application is local-first: document files, embeddings, the SQLite database, and conversations stay on your machine.
