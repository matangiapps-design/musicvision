"""Optional local text-to-music generation for MusicVision projects.

Uses Meta MusicGen through Hugging Face Transformers. This first integration
creates instrumental music (not sung lyrics) and is intentionally separate
from the video pipeline so generated audio can be reviewed before import.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


MAX_SECONDS = 30


def generate_music(
    prompt: str,
    output_path: Path,
    *,
    duration: int = 20,
    model_id: str = "facebook/musicgen-small",
) -> Path:
    """Generate an instrumental WAV from a natural-language music prompt."""
    if not prompt.strip():
        raise ValueError("A non-empty music prompt is required.")
    if not 1 <= duration <= MAX_SECONDS:
        raise ValueError(f"Duration must be between 1 and {MAX_SECONDS} seconds.")

    try:
        import torch
        import soundfile as sf
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError(
            "Music generation dependencies are missing. Install with: "
            "pip install 'transformers>=4.40' torch soundfile"
        ) from exc

    device = 0 if torch.cuda.is_available() else -1
    generator = pipeline(
        "text-to-audio",
        model=model_id,
        device=device,
    )
    result = generator(
        prompt,
        forward_params={"max_new_tokens": duration * 50},
    )
    audio = result["audio"]
    sample_rate = int(result["sampling_rate"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(output_path), audio, sample_rate)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="musicvision-generate-music",
        description="Generate a short instrumental track and import it into a MusicVision project.",
    )
    parser.add_argument("--project", required=True, help="Existing MusicVision project directory")
    parser.add_argument("--prompt", required=True, help="Describe genre, mood, tempo, and instruments")
    parser.add_argument("--duration", type=int, default=20, help=f"Length in seconds (1-{MAX_SECONDS}, default 20)")
    parser.add_argument("--model", default="facebook/musicgen-small", help="Hugging Face MusicGen model ID")
    parser.add_argument("--output", default=None, help="Optional output WAV path")
    args = parser.parse_args()

    try:
        from musicvision.project import ProjectService

        project_dir = Path(args.project).resolve()
        service = ProjectService.open(project_dir)
        output = (
            Path(args.output).resolve()
            if args.output
            else project_dir / "generated_music" / "musicgen_instrumental.wav"
        )
        print(f"Generating {args.duration}s instrumental with {args.model}…")
        generate_music(args.prompt, output, duration=args.duration, model_id=args.model)
        imported = service.import_audio(output)
        service.save_config()
        print(f"Generated WAV: {output}")
        print(f"Imported into project as: {imported}")
        print("Next: review the track, add lyrics separately if needed, then run MusicVision intake.")
    except Exception as exc:
        print(f"Music generation failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
