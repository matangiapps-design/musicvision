"""Hugging Face Hub connection endpoints.

The access token is read only from the server environment and is never returned
to the browser. Public model discovery works without a token.
"""
from __future__ import annotations

import asyncio
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/integrations/huggingface", tags=["integrations"])


def _token() -> str | None:
    configured = os.getenv("HUGGINGFACE_TOKEN") or os.getenv("HF_TOKEN")
    if configured:
        return configured.strip() or None
    # Respect credentials saved by `hf auth login` without requiring the
    # optional huggingface_hub package in the API's base installation.
    hf_home = os.getenv("HF_HOME", "~/.cache/huggingface")
    token_file = os.path.join(os.path.expanduser(hf_home), "token")
    try:
        with open(token_file, encoding="utf-8") as token_stream:
            return token_stream.read().strip() or None
    except OSError:
        return None


def _request_json(url: str, token: str | None = None) -> object:
    headers = {"Accept": "application/json", "User-Agent": "MusicVision/0.1"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    with urlopen(request, timeout=12) as response:
        return json.loads(response.read().decode("utf-8"))


@router.get("/status")
async def huggingface_status() -> dict:
    """Check whether the server's Hugging Face token is configured and valid."""
    token = _token()
    if not token:
        return {"configured": False, "authenticated": False, "message": "Set HUGGINGFACE_TOKEN on the backend."}
    try:
        identity = await asyncio.to_thread(_request_json, "https://huggingface.co/api/whoami-v2", token)
    except HTTPError as exc:
        if exc.code == 401:
            return {"configured": True, "authenticated": False, "message": "The configured token was rejected."}
        raise HTTPException(status_code=502, detail=f"Hugging Face returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Could not reach Hugging Face. Try again later.") from exc
    username = identity.get("name") if isinstance(identity, dict) else None
    return {
        "configured": True,
        "authenticated": True,
        "username": username,
        "message": "Hugging Face authentication is working.",
    }


@router.get("/models")
async def huggingface_models(
    search: str = Query(default="", max_length=100),
    limit: int = Query(default=12, ge=1, le=30),
) -> dict:
    """Search public Hugging Face models; never expose the configured token."""
    params = urlencode({"search": search, "limit": limit, "sort": "downloads", "direction": "-1"})
    token = _token()
    try:
        models = await asyncio.to_thread(
            _request_json, f"https://huggingface.co/api/models?{params}", token
        )
    except HTTPError as exc:
        if exc.code == 401:
            raise HTTPException(status_code=401, detail="The configured Hugging Face token was rejected.") from exc
        raise HTTPException(status_code=502, detail=f"Hugging Face returned HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Could not reach Hugging Face. Try again later.") from exc
    if not isinstance(models, list):
        raise HTTPException(status_code=502, detail="Hugging Face returned an unexpected model list.")
    return {
        "models": [
            {
                "id": item.get("id"),
                "pipeline_tag": item.get("pipeline_tag"),
                "downloads": item.get("downloads"),
                "likes": item.get("likes"),
                "gated": item.get("gated"),
            }
            for item in models
            if isinstance(item, dict) and item.get("id")
        ]
    }
