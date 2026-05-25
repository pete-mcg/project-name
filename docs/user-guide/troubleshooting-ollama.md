# Troubleshooting Ollama

local-rag depends on Ollama for local chat and embedding models. The default models are configured through environment variables.

If the UI shows that Ollama is unreachable:

1. Confirm the Docker Compose stack is running with `task up`.
2. Check container logs with `task logs -- ollama`.
3. Wait for first-run model downloads to finish.
4. Confirm the app container can reach the Ollama base URL configured in `.env`.

First-run model pulls can take several minutes and several gigabytes of disk space. Subsequent starts are usually much faster.

If a selected chat model fails to respond, choose another available model in Settings or pull the configured model into the Ollama runtime.
