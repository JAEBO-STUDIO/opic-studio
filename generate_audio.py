# OPIC Studio - generate Aoede MP3 files locally. No credentials in repository.
import argparse
import json
from pathlib import Path
from urllib.request import urlopen
from google.cloud import texttospeech

ROOT = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/JAEBO-STUDIO/opic-studio/main/audio_questions.json"
VOICE = "en-US-Chirp3-HD-Aoede"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=0, help="Generate only N missing clips; zero means all.")
    args = parser.parse_args()
    with urlopen(URL, timeout=30) as response:
        rows = json.load(response)
    out = ROOT / "audio"
    out.mkdir(exist_ok=True)
    # Only the completed list is published; incomplete runs can be resumed.
    index = out / "index.json"
    pending = [r for r in rows if not (out / r["file"]).is_file() or (out / r["file"]).stat().st_size == 0]
    if args.limit > 0:
        pending = pending[:args.limit]
    print(f"Total {len(rows)} clips; this run {len(pending)} new clips.")
    client = texttospeech.TextToSpeechClient()
    try:
        for i, row in enumerate(pending, 1):
            result = client.synthesize_speech(
                input=texttospeech.SynthesisInput(text=row["text"]),
                voice=texttospeech.VoiceSelectionParams(language_code="en-US", name=VOICE),
                audio_config=texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3),
                timeout=60,
            )
            if not result.audio_content:
                raise RuntimeError("Empty audio response")
            dest = out / row["file"]
            temp = dest.with_suffix(".tmp")
            temp.write_bytes(result.audio_content)
            temp.replace(dest)
            print(f"[{i}/{len(pending)}] {dest.name}", flush=True)
    finally:
        ready = [r["file"] for r in rows if (out / r["file"]).is_file() and (out / r["file"]).stat().st_size > 0]
        index.write_text(json.dumps({"voice":VOICE,"files":ready}, indent=2), encoding="utf-8")
        print(f"Ready: {len(ready)}/{len(rows)}. Folder: {out}")
    print("Done. Upload the audio folder to the repository.")

if __name__ == "__main__":
    main()
