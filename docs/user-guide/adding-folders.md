# Adding folders

The backend reads documents through a read-only bind mount. Configure the host folder in `.env`:

```env
DOCS_HOST_DIR=./sample-docs
```

Inside the backend container that folder is mounted at `/docs/sample`.

In the UI, open Settings and add the mounted folder path. The folder is saved locally so it can be reused across sessions.

Supported source formats are:

- `.txt`
- `.md`
- `.pdf`
- `.docx`

Use folders that contain files you are comfortable indexing locally. The app does not send document content to a cloud service, but it does persist local embeddings and snippets for retrieval.
