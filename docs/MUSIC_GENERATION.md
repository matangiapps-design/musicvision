# Local music generation (MusicGen)

MusicVision can now create a short **instrumental** track from a text prompt using
Meta's MusicGen model through Hugging Face Transformers. The generated WAV is
imported into the selected MusicVision project as its current song audio.

## Install

From the repository root:

```bash
uv sync --extra musicgen
```

The first run downloads the selected model weights. CUDA is used when available;
otherwise Transformers falls back to CPU (which can be slow).

## Generate an instrumental

```bash
musicvision-generate-music \
  --project ./my-video \
  --prompt "Hindi romantic classical instrumental, warm sarangi, bansuri, soft tabla, lush strings, slow  heartbreak mood" \
  --duration 25
```

The default model is `facebook/musicgen-small`. You can select another compatible
MusicGen checkpoint with `--model`, and change the output location with
`--output`.

## Genre prompt examples

- **Hindi romantic classical:** "Indian romantic classical instrumental, sarangi, bansuri, gentle tabla, expressive violin, intimate and wistful."
- **Bollywood orchestral:** "Cinematic Bollywood instrumental, sweeping strings, piano, dholak, tabla, emotional crescendo."
- **Lo-fi:** "Warm mellow lo-fi hip hop instrumental, dusty drums, soft electric piano, vinyl texture, relaxed evening mood."
- **Devotional:** "Peaceful Indian devotional instrumental, tanpura drone, bansuri, santoor, soft tabla, meditative and uplifting."
- **EDM:** "Melodic progressive house instrumental, bright synth arpeggios, punchy electronic drums, euphoric build and drop."

## Important limits

- This integration generates **instrumental music**, not sung lyrics or a cloned
  singer. Add lyrics separately; use the Seed-VC singing-conversion workflow when
  converting a vocal performance into an authorised reference voice.
- MusicGen generation is capped at 30 seconds per request in this integration.
  It is intended for previews, short cues, and backing-track experiments—not a
  finished three-to-four-minute song.
- Review the generated audio before running the normal MusicVision intake and
  music-video pipeline.
