from __future__ import annotations

import asyncio

from musicvision.api import huggingface


def test_status_without_token(monkeypatch):
    monkeypatch.delenv("HUGGINGFACE_TOKEN", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)

    result = asyncio.run(huggingface.huggingface_status())

    assert result["configured"] is False
    assert result["authenticated"] is False


def test_status_validates_server_token(monkeypatch):
    monkeypatch.setenv("HUGGINGFACE_TOKEN", "hf-test-token")
    monkeypatch.setattr(
        huggingface,
        "_request_json",
        lambda url, token: {"name": "test-user"},
    )

    result = asyncio.run(huggingface.huggingface_status())

    assert result["configured"] is True
    assert result["authenticated"] is True
    assert result["username"] == "test-user"
    assert "hf-test-token" not in str(result)


def test_model_search_returns_safe_model_fields(monkeypatch):
    monkeypatch.setenv("HUGGINGFACE_TOKEN", "hf-test-token")
    captured = {}

    def fake_request(url, token):
        captured["url"] = url
        captured["token"] = token
        return [
            {
                "id": "example/model",
                "pipeline_tag": "text-to-image",
                "downloads": 100,
                "likes": 5,
                "gated": False,
                "private_token": "must-not-leak",
            }
        ]

    monkeypatch.setattr(huggingface, "_request_json", fake_request)
    result = asyncio.run(huggingface.huggingface_models(search="image", limit=5))

    assert captured["token"] == "hf-test-token"
    assert "search=image" in captured["url"]
    assert result["models"] == [
        {
            "id": "example/model",
            "pipeline_tag": "text-to-image",
            "downloads": 100,
            "likes": 5,
            "gated": False,
        }
    ]
    assert "must-not-leak" not in str(result)
