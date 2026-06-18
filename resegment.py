# -*- coding: utf-8 -*-
"""把過長的字幕依標點斷成較短的多條,時間軸按字數比例分配。"""
import io, shutil, sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "網路攻防實務.srt"
THRESHOLD = 24   # 超過這個字數才切
MAXLEN = 20      # 每條目標最長字數
PUNC = set("。！？!?；;，、：:,…")

def to_ms(s):
    h, m, rest = s.split(":")
    sec, ms = rest.split(",")
    return ((int(h) * 60 + int(m)) * 60 + int(sec)) * 1000 + int(ms)

def to_ts(ms):
    ms = max(0, int(round(ms)))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def wrap(text, maxlen):
    pieces, cur = [], ""
    for ch in text:
        cur += ch
        if ch in PUNC:
            pieces.append(cur); cur = ""
    if cur:
        pieces.append(cur)
    hard = []
    for p in pieces:
        while len(p) > maxlen:
            hard.append(p[:maxlen]); p = p[maxlen:]
        if p:
            hard.append(p)
    lines, buf = [], ""
    for p in hard:
        if buf and len(buf) + len(p) > maxlen:
            lines.append(buf); buf = p
        else:
            buf += p
    if buf:
        lines.append(buf)
    return lines or [text]

# 解析
raw = io.open(PATH, encoding="utf-8").read().replace("\r\n", "\n")
blocks = [b for b in raw.split("\n\n") if b.strip()]
cues = []
for b in blocks:
    ls = [x for x in b.split("\n") if x.strip() != "" or True]
    ls = b.split("\n")
    # 找時間行
    tline = next((x for x in ls if "-->" in x), None)
    if not tline:
        continue
    ti = ls.index(tline)
    start, end = [x.strip() for x in tline.split("-->")]
    text = "".join(ls[ti + 1:]).strip()
    cues.append((to_ms(start), to_ms(end), text))

# 斷句
out = []
split_cnt = 0
for s, e, text in cues:
    if len(text) <= THRESHOLD:
        out.append((s, e, text)); continue
    lines = wrap(text, MAXLEN)
    if len(lines) == 1:
        out.append((s, e, text)); continue
    split_cnt += 1
    total = sum(len(x) for x in lines) or 1
    cum = 0
    for ln in lines:
        a = s + (e - s) * cum / total
        cum += len(ln)
        b = s + (e - s) * cum / total
        out.append((a, b, ln))

# 寫出
shutil.copyfile(PATH, PATH.rsplit(".srt", 1)[0] + ".long.srt")
with io.open(PATH, "w", encoding="utf-8") as f:
    for i, (s, e, text) in enumerate(out, 1):
        f.write(f"{i}\n{to_ts(s)} --> {to_ts(e)}\n{text}\n\n")

print(f"{PATH}: 原 {len(cues)} 條 -> {len(out)} 條(切了 {split_cnt} 條過長字幕);備份 -> {PATH.rsplit('.srt',1)[0]}.long.srt")
