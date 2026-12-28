"""fmv_transcribe.py: Japanese transcript with timings for one movie's audio (faster-whisper, in work/venv).

    work/venv/Scripts/python -X utf8 tools/fmv_transcribe.py work/fmv/M1.wav [--model large-v3] [--start S --end S]

Writes <wav>.<model>.tsv: start, end (seconds), text. VAD stays off: with it on, short shouts over music go missing.
Whisper invents lines in silences and mishears names, so the subtitle sheet (fmv/*.tsv) is corrected by hand."""
import argparse
import os
import site
from pathlib import Path

for lib in Path(site.getsitepackages()[-1]).glob("nvidia/*/bin"):  # pip's CUDA DLLs (nvidia-cublas-cu12, -cudnn-cu12)
    os.add_dll_directory(str(lib))
    os.environ["PATH"] = f"{lib};{os.environ['PATH']}"
from faster_whisper import WhisperModel  # noqa: E402

PROMPT = "ケイジ、ティズ、シルカ、リィリィ、J.B.ランドシーカー、ハンター、オートマータ、ギアドライブ、旧都市、空間、暴走。"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wav", type=Path, nargs="+")
    ap.add_argument("--model", default="large-v3")
    ap.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float)
    a = ap.parse_args()
    model = WhisperModel(a.model, device=a.device, compute_type="int8_float16" if a.device == "cuda" else "int8")
    clip = [a.start, a.end] if a.end else [a.start]
    for wav in a.wav:
        segments, _ = model.transcribe(str(wav), language="ja", vad_filter=False, word_timestamps=True,
                                       condition_on_previous_text=False, initial_prompt=PROMPT, clip_timestamps=clip)
        rows = []
        for segment in segments:  # one row per sentence: a segment can run several together
            line = []
            for word in segment.words:
                line.append(word)
                if word is segment.words[-1] or word.word.strip().endswith(("。", "?", "？", "!", "！")):
                    text = "".join(w.word for w in line).strip()
                    rows.append(f"{line[0].start:.2f}\t{line[-1].end:.2f}\t{text}")
                    line = []
        out = wav.with_suffix(f".{a.model}.tsv")
        out.write_text("\n".join(rows) + "\n", encoding="utf-8")
        print(f"{out}: {len(rows)} lines", flush=True)


if __name__ == "__main__":
    main()
