"""MCP server exposing Wan 2.1 video generation to MusicVision-compatible clients.

Configure WAN_REPO_DIR and the checkpoint environment variables before starting.
The server calls the official Wan2.1 generate.py CLI and never downloads model weights.
"""
from __future__ import annotations

import os
import subprocess
import uuid
from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("musicvision-wan21")

TASKS = {
    "t2v-1.3B": "WAN_T2V_1_3B_CKPT",
    "t2v-14B": "WAN_T2V_14B_CKPT",
    "i2v-14B": "WAN_I2V_14B_CKPT",
}
SIZES = {
    "t2v-1.3B": {"832*480", "480*832"},
    "t2v-14B": {"1280*720", "720*1280", "832*480", "480*832"},
    "i2v-14B": {"1280*720", "720*1280"},
}


def _paths(task: str) -> tuple[Path, Path, Path]:
    repo = Path(os.environ.get("WAN_REPO_DIR", "")).expanduser().resolve()
    checkpoint_value = os.environ.get(TASKS[task], "")
    if not repo.is_dir() or not (repo / "generate.py").is_file():
        raise ValueError("Set WAN_REPO_DIR to a local Wan2.1 checkout containing generate.py.")
    if not checkpoint_value:
        raise ValueError(f"Set {TASKS[task]} to the downloaded checkpoint directory.")
    checkpoint = Path(checkpoint_value).expanduser().resolve()
    if not checkpoint.is_dir():
        raise ValueError(f"Wan checkpoint directory does not exist: {checkpoint}")
    output = Path(os.environ.get("WAN_OUTPUT_DIR", "./outputs/wan21")).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    return repo, checkpoint, output


@mcp.tool()
def wan_status() -> str:
    """Check Wan2.1 checkout and configured model checkpoints without loading a model."""
    repo_value = os.environ.get("WAN_REPO_DIR", "")
    repo = Path(repo_value).expanduser() if repo_value else None
    lines = [
        f"WAN_REPO_DIR: {repo if repo else 'not set'}",
        f"generate.py: {'available' if repo and (repo / 'generate.py').is_file() else 'missing'}",
    ]
    for task, variable in TASKS.items():
        value = os.environ.get(variable, "")
        lines.append(f"{task} checkpoint ({variable}): {'available' if value and Path(value).expanduser().is_dir() else 'not configured'}")
    lines.append(f"WAN_OUTPUT_DIR: {Path(os.environ.get('WAN_OUTPUT_DIR', './outputs/wan21')).expanduser()}")
    return "\n".join(lines)


@mcp.tool()
def wan_generate_video(
    prompt: str,
    model: Literal["t2v-1.3B", "t2v-14B"] = "t2v-1.3B",
    size: str = "832*480",
    frame_num: int = 81,
    offload_model: bool = True,
    t5_cpu: bool = True,
) -> str:
    """Generate a text-to-video clip with Wan 2.1 and return its MP4 path."""
    return _generate(prompt, model, size, frame_num, None, offload_model, t5_cpu)


@mcp.tool()
def wan_generate_video_from_image(
    prompt: str,
    image_path: str,
    size: str = "1280*720",
    frame_num: int = 81,
    offload_model: bool = True,
    t5_cpu: bool = True,
) -> str:
    """Animate a local reference image with Wan 2.1 I2V and return its MP4 path."""
    return _generate(prompt, "i2v-14B", size, frame_num, image_path, offload_model, t5_cpu)


def _generate(
    prompt: str,
    model: str,
    size: str,
    frame_num: int,
    image_path: str | None,
    offload_model: bool,
    t5_cpu: bool,
) -> str:
    if not prompt.strip() or len(prompt) > 4000:
        raise ValueError("Prompt must contain 1–4000 characters.")
    if frame_num < 5 or frame_num > 161 or (frame_num - 1) % 4 != 0:
        raise ValueError("frame_num must be between 5 and 161 and follow the 4n+1 frame rule.")
    if size not in SIZES[model]:
        raise ValueError(f"Unsupported size for {model}. Choose one of: {', '.join(sorted(SIZES[model]))}.")
    if model == "i2v-14B":
        if not image_path:
            raise ValueError("An image_path is required for image-to-video generation.")
        image = Path(image_path).expanduser().resolve()
        if not image.is_file():
            raise ValueError("The supplied image_path must point to an existing local image file.")
    else:
        image = None

    repo, checkpoint, output_dir = _paths(model)
    output_file = output_dir / f"wan21-{uuid.uuid4().hex}.mp4"
    command = [
        os.environ.get("WAN_PYTHON", "python"),
        str(repo / "generate.py"),
        "--task", model,
        "--size", size,
        "--frame_num", str(frame_num),
        "--ckpt_dir", str(checkpoint),
        "--prompt", prompt,
        "--save_file", str(output_file),
    ]
    if image:
        command.extend(["--image", str(image)])
    if offload_model:
        command.extend(["--offload_model", "True"])
    if t5_cpu:
        command.append("--t5_cpu")

    timeout = int(os.environ.get("WAN_GENERATION_TIMEOUT_SECONDS", "7200"))
    try:
        result = subprocess.run(
            command,
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Wan2.1 generation exceeded the {timeout}s timeout.") from exc

    if result.returncode != 0:
        details = (result.stderr or result.stdout or "No diagnostic output")[-6000:]
        raise RuntimeError(f"Wan2.1 exited with code {result.returncode}:\n{details}")
    if not output_file.is_file():
        raise RuntimeError("Wan2.1 finished without creating the expected MP4 output.")
    return f"Generated video: {output_file}"


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
