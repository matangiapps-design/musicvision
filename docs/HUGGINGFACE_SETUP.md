# Hugging Face connection

MusicVision uses Hugging Face Hub in two ways:

1. The existing local model-download workflow uses `huggingface-hub` from the optional `ml` dependencies.
2. The API exposes server-side connection and public model discovery endpoints:
   - `GET /api/integrations/huggingface/status`
   - `GET /api/integrations/huggingface/models?search=video&limit=12`

## Configure the backend

Create or update the backend `.env` file:

```dotenv
HUGGINGFACE_TOKEN=hf_your_token_here
```

Create a token at https://huggingface.co/settings/tokens. Use the minimum read permissions needed for private or gated model access. Never put the token in React/Vite environment variables, HTML, browser storage, GitHub Pages, or a committed file.

Restart the MusicVision API, then open:

- `http://YOUR_BACKEND_HOST:8000/api/integrations/huggingface/status`
- `http://YOUR_BACKEND_HOST:8000/docs` and find the Hugging Face integration endpoints.

A successful status response reports `authenticated: true` and the Hugging Face username. The token itself is never returned. Model search can list public models even when no token is configured.

## iPhone use

Open the deployed backend's HTTPS Swagger page in Safari: `https://YOUR_BACKEND_HOST/docs`. The endpoints can be tested from the browser; no CLI installation is required on iPhone. The backend must be deployed and reachable over HTTPS for remote use.

## CLI (server only)

Install the current CLI on the Linux/macOS backend or workstation:

```bash
curl -LsSf https://hf.co/cli/install.sh | bash
hf auth login
hf auth whoami
```

The CLI is optional for the API connection. The existing MusicVision model-weight download workflow remains the mechanism for downloading model files into its configured cache. This integration adds authentication diagnostics and model discovery; it does not claim that arbitrary Hugging Face models are automatically runnable as MusicVision image/video engines. Check each model's hardware requirements and license before use.
