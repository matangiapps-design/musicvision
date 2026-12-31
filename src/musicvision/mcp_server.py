"""MCP tools for running MusicVision's local long-form video pipeline.

The server delegates to MusicVision's existing CLI so it reuses the project's
scene segmentation, engine-specific sub-clip chaining, and FFmpeg assembly.
It does not download model weights or start GPU inference until a tool is called.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("MusicVision")


def _project_path(project_dir: str) -> Path:
    path = Path(project_dir).expanduser().resolve()
    if not path.is_dir():
        raise ValueError(f"Project directory does not exist: {path}")
    if not (path / "project.yaml").is_file():
        raise ValueError(f"Not a MusicVision project (project.yaml missing): {path}")
    return path


def _run_cli(project: Path, *args: str) -> str:
    command = [sys.executable, "-m", "musicvision.cli", *args, "--project", str(project)]
    try:
        result = subprocess.run(
            command,
            cwd=project,
            capture_output=True,
            text=True,
            check=False,
            timeout=24 * 60 * 60,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"MusicVision command timed out: {' '.join(command)}") from exc
    output = (result.stdout + "\n" + result.stderr).strip()
    if result.returncode:
        raise RuntimeError(
            f"MusicVision exited with code {result.returncode}.\n{output[-12000:]}"
        )
    return output[-12000:] or "Command completed successfully."


@mcp.tool()
def generate_video_clips(project_dir: str, engine: str = "humo") -> str:
    """Generate all pending scene clips in an existing MusicVision project.

    Use 'humo' for the existing Wan/HuMo-derived audio-reactive engine or
    'ltx_video' for LTX-Video 2. Long scenes are split by the pipeline into
    supported sub-clips and chained for visual continuity.
    """
    if engine not in {"humo", "ltx_video"}:
        raise ValueError("engine must be 'humo' or 'ltx_video'")
    project = _project_path(project_dir)
    return _run_cli(project, "generate-video", "--engine", engine)


@mcp.tool()
def assemble_video(project_dir: str, approved_only: bool = False) -> str:
    """Assemble generated scene clips and the project's original audio into MP4."""
    project = _project_path(project_dir)
    args = ["assemble"]
    if approved_only:
        args.append("--approved-only")
    return _run_cli(project, *args)


@mcp.tool()
def generate_long_video(project_dir: str, engine: str = "humo") -> str:
    """Generate and assemble a long-form MusicVision project, including 5-minute videos.

    The project must already contain its audio, scene segmentation, prompts, and
    reference images. The pipeline renders scene-sized clips, chains sub-clips
    when required, then assembles the complete timeline with the original audio.
    """
    if engine not in {"humo", "ltx_video"}:
        raise ValueError("engine must be 'humo' or 'ltx_video'")
    project = _project_path(project_dir)
    generation = _run_cli(project, "generate-video", "--engine", engine)
    assembly = _run_cli(project, "assemble")
    return "VIDEO GENERATION\n" + generation + "\n\nASSEMBLY\n" + assembly


if __name__ == "__main__":
    mcp.run()
