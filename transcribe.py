# -*- coding: utf-8 -*-
import sys, time, io
from faster_whisper import WhisperModel
import opencc

cc = opencc.OpenCC('s2twp')  # Simplified -> Traditional (Taiwan, with phrases)

def ts(t):
    if t < 0: t = 0
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        ms = 0; s += 1
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

INFILE = sys.argv[1]
OUTSRT = sys.argv[2]
PROMPT = sys.argv[3] if len(sys.argv) > 3 else ""

print(f"[load] large-v3 on cuda int8 ...", flush=True)
model = WhisperModel("large-v3", device="cuda", compute_type="int8")
print(f"[start] {INFILE}", flush=True)
t0 = time.time()

segments, info = model.transcribe(
    INFILE,
    language="zh",
    beam_size=5,
    vad_filter=True,
    vad_parameters=dict(min_silence_duration_ms=500, max_speech_duration_s=20),
    initial_prompt=PROMPT,
    condition_on_previous_text=False,
    compression_ratio_threshold=2.4,
    temperature=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
)
print(f"[info] duration={info.duration:.1f}s", flush=True)

with io.open(OUTSRT, "w", encoding="utf-8") as f:
    i = 0
    for seg in segments:
        i += 1
        text = cc.convert(seg.text.strip())
        f.write(f"{i}\n{ts(seg.start)} --> {ts(seg.end)}\n{text}\n\n")
        f.flush()
        if i % 20 == 0:
            el = time.time() - t0
            print(f"[{i}] {seg.end:.0f}/{info.duration:.0f}s  elapsed={el:.0f}s", flush=True)

print(f"[done] {OUTSRT}  segments={i}  elapsed={time.time()-t0:.0f}s", flush=True)
