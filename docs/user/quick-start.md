---
title: Quick start
---

# Quick start

Setup the config. 

```shell
cp .env.example .env
```

Configure `DOCS_HOST_DIR` to point to the folder containing your desired documents to index.

```env
DOCS_HOST_DIR=path/to/your/folder
```

Start the container.

```shell
task up
```

First run pulls Ollama model weights (~2-3 GB) and takes several minutes. Subsequent runs are fast.

Open `http://localhost:5173`.

In the UI, open Settings and add `/docs/sample`, then run indexing. (This is because your documents mount read-only at `/docs/sample` in the app container).

You are ready to ask questions in chat.

# Other Commands

```shell
# To pull new repo changes since you have last built
task rebuild

# To stop
task down

# To wipe local index and database volumes
task reset
```

