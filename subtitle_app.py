# -*- coding: utf-8 -*-
"""
自動字幕轉檔校對工具  (Subtitle Auto-Transcribe & Proofread)
- 拖放影片/音檔 → faster-whisper 轉錄 → OpenCC 繁體 → 詞庫校對 → 輸出 .srt
- 校對詞庫為外部可編輯檔(逐次累積,越用越準)
"""
import os
import sys
import threading
import queue
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# 拖放(可選)
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except Exception:
    HAS_DND = False

APP_TITLE = "自動字幕轉檔校對"
APP_VERSION = "1.0.0"
DEVELOPER = "H2C 工作室"
LICENSE_NAME = "Apache License 2.0"
MEDIA_EXTS = (".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".ts",
              ".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".wma")

# ---------------------------------------------------------------- 路徑/詞庫
def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def resource_path(name):
    """打包後資源(圖示等)的路徑;frozen 時在 _MEIPASS。"""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, name)

GLOSSARY_PATH = os.path.join(app_dir(), "字幕校對詞庫.txt")

DEFAULT_GLOSSARY = """\
# ===== 字幕校對詞庫 =====
# 格式:  錯誤詞=>正確詞       （# 開頭為註解，空白行略過）
# 由上而下依序套用，請把「長詞」放在「短詞」前面，避免互相干擾。
# 你可以隨時新增規則,存檔後重新轉檔即可生效。

# ---- 通用:台灣用語 / 繁簡轉換殘留(適用各種影片)----
賬=>帳
熒幕=>螢幕
影象=>影像
演演算法=>演算法
擴充套件=>擴展
分割槽=>分割區
許可權=>權限

# ---- 資安主題(資安/零信任類影片才啟用,其他主題請刪除本區)----
# 「零信任」常見誤聽變體
靈性認識=>零信任
靈性認=>零信任
靈性人=>零信任
您信任=>零信任
領信任=>零信任
零星論=>零信任
明信任=>零信任
人性認=>零信任
理應信任=>零信任
零信證=>零信任
# 資安/資通 同音字
治安=>資安
自安=>資安
自通=>資通
直通=>資通
諮通=>資通
支通=>資通
房都=>防毒
房東=>防毒
害入=>駭入
主態=>組態
中置=>裝置
# 術語
謹知原則=>僅知原則
緊支原則=>僅知原則
僅次原則=>僅知原則
為分割=>微分割
維分段=>微分段
新人推斷=>信任推斷
JNIST=>NIST
"""

def ensure_glossary():
    if not os.path.exists(GLOSSARY_PATH):
        with open(GLOSSARY_PATH, "w", encoding="utf-8") as f:
            f.write(DEFAULT_GLOSSARY)

def load_rules():
    rules = []
    if not os.path.exists(GLOSSARY_PATH):
        return rules
    with open(GLOSSARY_PATH, "r", encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if "=>" in s:
                a, b = s.split("=>", 1)
                a = a.strip()
                if a:
                    rules.append((a, b.strip()))
    return rules

# ---------------------------------------------------------------- SRT 工具
def ts(t):
    if t < 0:
        t = 0
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        ms = 0; s += 1
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

# ---------------------------------------------------------------- 轉錄核心(GUI / CLI 共用)
def is_gpu_runtime_error(e):
    s = str(e).lower()
    return any(k in s for k in ("cublas", "cuda", "cudnn", "gpu", "device", "out of memory"))


def transcribe_file_core(model, path, language, prompt, cc, rules,
                         on_progress=None, is_cancelled=None):
    """轉錄單一檔並寫出 .srt,回傳 (段數, 校對段數)。GPU 執行期錯誤會往外丟。"""
    def _do(use_vad):
        return model.transcribe(
            path, language=language, beam_size=5,
            vad_filter=use_vad,
            vad_parameters=dict(min_silence_duration_ms=500, max_speech_duration_s=20),
            initial_prompt=prompt or None,
            condition_on_previous_text=False,
            compression_ratio_threshold=2.4,
            temperature=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        )
    try:
        segments, info = _do(True)
    except Exception as ve:
        if is_gpu_runtime_error(ve):
            raise
        segments, info = _do(False)   # VAD(onnxruntime)不可用 → 無 VAD

    dur = max(info.duration, 0.1)
    out = os.path.splitext(path)[0] + ".srt"
    n = changed = 0
    with open(out, "w", encoding="utf-8") as f:
        for seg in segments:
            if is_cancelled and is_cancelled():
                break
            text = seg.text.strip()
            if cc:
                text = cc.convert(text)
            if rules:
                before = text
                for a, b in rules:
                    if a in text:
                        text = text.replace(a, b)
                if text != before:
                    changed += 1
            n += 1
            f.write(f"{n}\n{ts(seg.start)} --> {ts(seg.end)}\n{text}\n\n")
            if on_progress and n % 10 == 0:
                on_progress(min(99, seg.end / dur * 100), seg.end, dur, n)
    return n, changed


_SEG_PUNC = set("。！？!?；;，、：:,…")

def _wrap_text(text, maxlen):
    pieces, cur = [], ""
    for ch in text:
        cur += ch
        if ch in _SEG_PUNC:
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

def resegment_srt(path, threshold=24, maxlen=20):
    """把過長字幕依標點切成較短多條,時間軸按字數比例分配。回傳 (原條數, 新條數)。"""
    def to_ms(s):
        h, m, rest = s.split(":"); sec, ms = rest.split(",")
        return ((int(h) * 60 + int(m)) * 60 + int(sec)) * 1000 + int(ms)
    def to_ts(ms):
        ms = max(0, int(round(ms)))
        h = ms // 3600000; ms %= 3600000
        m = ms // 60000; ms %= 60000
        s = ms // 1000; ms %= 1000
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    raw = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    blocks = [b for b in raw.split("\n\n") if b.strip()]
    cues = []
    for b in blocks:
        ls = b.split("\n")
        tl = next((x for x in ls if "-->" in x), None)
        if not tl:
            continue
        ti = ls.index(tl)
        a, e = [x.strip() for x in tl.split("-->")]
        cues.append((to_ms(a), to_ms(e), "".join(ls[ti + 1:]).strip()))
    out = []
    for s, e, text in cues:
        if len(text) <= threshold:
            out.append((s, e, text)); continue
        lines = _wrap_text(text, maxlen)
        if len(lines) == 1:
            out.append((s, e, text)); continue
        total = sum(len(x) for x in lines) or 1
        cum = 0
        for ln in lines:
            a = s + (e - s) * cum / total
            cum += len(ln)
            out.append((a, s + (e - s) * cum / total, ln))
    with open(path, "w", encoding="utf-8") as f:
        for i, (s, e, text) in enumerate(out, 1):
            f.write(f"{i}\n{to_ts(s)} --> {to_ts(e)}\n{text}\n\n")
    return len(cues), len(out)


def pick_device(choice):
    if choice == "GPU":
        return "cuda"
    if choice == "CPU":
        return "cpu"
    try:
        import ctranslate2
        return "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
    except Exception:
        return "cpu"


# ---------------------------------------------------------------- 主程式
class App:
    def __init__(self, root):
        self.root = root
        root.title(f"{APP_TITLE}  v{APP_VERSION}")
        root.geometry("760x620")
        root.minsize(680, 580)
        try:
            root.iconbitmap(resource_path("app.ico"))
        except Exception:
            pass

        self.q = queue.Queue()
        self.worker = None
        self.cancel_flag = threading.Event()
        self.model_cache = {}
        self.files = []

        ensure_glossary()
        self._build_ui()
        self.root.after(120, self._poll)

    # ---------- UI ----------
    def _build_ui(self):
        pad = dict(padx=10, pady=6)
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # 標題
        top = ttk.Frame(self.root); top.pack(fill="x", **pad)
        ttk.Label(top, text="🎬 自動字幕轉檔校對",
                  font=("Microsoft JhengHei", 15, "bold")).pack(side="left")
        ttk.Button(top, text="關於", width=6, command=self.show_about).pack(side="right")

        # 拖放/檔案清單
        mid = ttk.LabelFrame(self.root, text="待處理檔案(可拖放影片到下方,或按「加入檔案」)")
        mid.pack(fill="both", expand=True, padx=10, pady=4)
        self.listbox = tk.Listbox(mid, height=7, activestyle="none")
        self.listbox.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        sb = ttk.Scrollbar(mid, command=self.listbox.yview); sb.pack(side="left", fill="y", pady=8)
        self.listbox.config(yscrollcommand=sb.set)
        btns = ttk.Frame(mid); btns.pack(side="left", fill="y", padx=8, pady=8)
        ttk.Button(btns, text="加入檔案", command=self.add_files).pack(fill="x", pady=2)
        ttk.Button(btns, text="移除選取", command=self.remove_selected).pack(fill="x", pady=2)
        ttk.Button(btns, text="全部清除", command=self.clear_files).pack(fill="x", pady=2)

        if HAS_DND:
            self.listbox.drop_target_register(DND_FILES)
            self.listbox.dnd_bind("<<Drop>>", self.on_drop)

        # 設定
        opt = ttk.LabelFrame(self.root, text="設定")
        opt.pack(fill="x", padx=10, pady=4)
        r1 = ttk.Frame(opt); r1.pack(fill="x", padx=8, pady=6)
        ttk.Label(r1, text="模型:").pack(side="left")
        self.model_var = tk.StringVar(value="large-v3")
        ttk.Combobox(r1, textvariable=self.model_var, width=12, state="readonly",
                     values=["large-v3", "medium", "small", "base", "tiny"]).pack(side="left", padx=(2, 16))
        ttk.Label(r1, text="裝置:").pack(side="left")
        self.device_var = tk.StringVar(value="自動")
        ttk.Combobox(r1, textvariable=self.device_var, width=8, state="readonly",
                     values=["自動", "GPU", "CPU"]).pack(side="left", padx=(2, 16))
        ttk.Label(r1, text="語言:").pack(side="left")
        self.lang_var = tk.StringVar(value="中文")
        ttk.Combobox(r1, textvariable=self.lang_var, width=8, state="readonly",
                     values=["中文", "自動", "英文", "日文"]).pack(side="left", padx=2)

        r2 = ttk.Frame(opt); r2.pack(fill="x", padx=8, pady=2)
        self.fix_var = tk.BooleanVar(value=True)
        self.zh_var = tk.BooleanVar(value=True)
        self.reseg_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(r2, text="套用校對詞庫", variable=self.fix_var).pack(side="left")
        ttk.Checkbutton(r2, text="轉繁體", variable=self.zh_var).pack(side="left", padx=10)
        ttk.Checkbutton(r2, text="過長自動斷句", variable=self.reseg_var).pack(side="left", padx=10)
        ttk.Button(r2, text="編輯詞庫", command=self.edit_glossary).pack(side="left", padx=6)

        r3 = ttk.Frame(opt); r3.pack(fill="x", padx=8, pady=6)
        ttk.Label(r3, text="主題提示詞(可留空,有助術語辨識):").pack(side="left")
        self.prompt_var = tk.StringVar(value="")
        ttk.Entry(r3, textvariable=self.prompt_var).pack(side="left", fill="x", expand=True, padx=6)

        # 進度
        prog = ttk.Frame(self.root); prog.pack(fill="x", padx=10, pady=(8, 2))
        self.start_btn = ttk.Button(prog, text="▶ 開始轉檔", command=self.start)
        self.start_btn.pack(side="left")
        self.cancel_btn = ttk.Button(prog, text="■ 取消", command=self.cancel, state="disabled")
        self.cancel_btn.pack(side="left", padx=6)
        self.pbar = ttk.Progressbar(prog, mode="determinate", maximum=100)
        self.pbar.pack(side="left", fill="x", expand=True, padx=8)

        # 紀錄
        logf = ttk.LabelFrame(self.root, text="處理紀錄")
        logf.pack(fill="both", expand=True, padx=10, pady=(2, 10))
        self.log = tk.Text(logf, height=9, wrap="word", state="disabled",
                           font=("Consolas", 9))
        self.log.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        lsb = ttk.Scrollbar(logf, command=self.log.yview); lsb.pack(side="left", fill="y", pady=8)
        self.log.config(yscrollcommand=lsb.set)

        self._logline("就緒。" + ("(拖放已啟用)" if HAS_DND else "(未安裝拖放模組,請用「加入檔案」)"))

        # 頁尾署名
        ttk.Label(self.root, text=f"{DEVELOPER}開發 · {LICENSE_NAME} · v{APP_VERSION}",
                  foreground="#888").pack(side="bottom", pady=(0, 6))

    def show_about(self):
        messagebox.showinfo(
            "關於",
            f"{APP_TITLE}  v{APP_VERSION}\n\n"
            f"開發:{DEVELOPER} (H2C Studio)\n"
            f"授權:{LICENSE_NAME}\n"
            f"Copyright © 2026 {DEVELOPER}\n\n"
            "影片/音檔自動轉繁體字幕,並依可編輯詞庫校對。\n"
            "底層:faster-whisper(Whisper)+ OpenCC。\n\n"
            "本軟體依 Apache-2.0 釋出,並使用多個開源元件\n"
            "(詳見隨附的 LICENSE 與 NOTICE 檔)。")

    # ---------- 檔案 ----------
    def on_drop(self, event):
        for p in self.root.tk.splitlist(event.data):
            self._add_path(p)

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="選擇影片/音檔",
            filetypes=[("影片/音檔", " ".join("*" + e for e in MEDIA_EXTS)), ("所有檔案", "*.*")])
        for p in paths:
            self._add_path(p)

    def _add_path(self, p):
        p = os.path.normpath(p)
        if not os.path.isfile(p):
            return
        if os.path.splitext(p)[1].lower() not in MEDIA_EXTS:
            self._logline(f"略過(非影音檔):{os.path.basename(p)}")
            return
        if p not in self.files:
            self.files.append(p)
            self.listbox.insert("end", p)

    def remove_selected(self):
        for i in reversed(self.listbox.curselection()):
            self.listbox.delete(i)
            del self.files[i]

    def clear_files(self):
        self.listbox.delete(0, "end")
        self.files = []

    def edit_glossary(self):
        ensure_glossary()
        try:
            os.startfile(GLOSSARY_PATH)  # Windows
        except Exception:
            messagebox.showinfo("詞庫位置", GLOSSARY_PATH)

    # ---------- 流程控制 ----------
    def start(self):
        if self.worker and self.worker.is_alive():
            return
        if not self.files:
            messagebox.showwarning(APP_TITLE, "請先加入要轉檔的影片或音檔。")
            return
        self.cancel_flag.clear()
        self.start_btn.config(state="disabled")
        self.cancel_btn.config(state="normal")
        cfg = dict(
            files=list(self.files),
            model=self.model_var.get(),
            device=self.device_var.get(),
            lang=self.lang_var.get(),
            fix=self.fix_var.get(),
            zh=self.zh_var.get(),
            reseg=self.reseg_var.get(),
            prompt=self.prompt_var.get().strip(),
        )
        self.worker = threading.Thread(target=self._run, args=(cfg,), daemon=True)
        self.worker.start()

    def cancel(self):
        self.cancel_flag.set()
        self._logline("⏹ 取消中…(會在目前段落結束後停止)")

    # ---------- 背景工作 ----------
    def _run(self, cfg):
        try:
            import ctranslate2
            from faster_whisper import WhisperModel
        except Exception as e:
            self.q.put(("error", f"無法載入 faster-whisper:{e}"))
            self.q.put(("done", None))
            return

        # 裝置/計算型別
        dev = cfg["device"]
        if dev == "自動":
            try:
                device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            except Exception:
                device = "cpu"
        else:
            device = "cuda" if dev == "GPU" else "cpu"
        compute = "int8"  # GTX16xx/相容性最佳

        lang_map = {"中文": "zh", "英文": "en", "日文": "ja", "自動": None}
        language = lang_map.get(cfg["lang"], "zh")

        # OpenCC
        cc = None
        if cfg["zh"]:
            try:
                import opencc
                cc = opencc.OpenCC("s2twp")
            except Exception:
                self.q.put(("log", "⚠ 找不到 OpenCC,略過繁體轉換。"))

        rules = load_rules() if cfg["fix"] else []

        # 載入模型(快取)
        key = (cfg["model"], device, compute)
        model = self.model_cache.get(key)
        if model is None:
            self.q.put(("log", f"載入模型 {cfg['model']} ({device}/{compute})… 首次需下載,請稍候"))
            try:
                model = WhisperModel(cfg["model"], device=device, compute_type=compute)
            except Exception as e:
                if device == "cuda":
                    # GPU 載入失敗(無 CUDA 環境/顯卡不支援)→ 自動退回 CPU
                    self.q.put(("log", f"⚠ GPU 載入失敗,改用 CPU:{e}"))
                    device = "cpu"
                    key = (cfg["model"], device, compute)
                    try:
                        model = WhisperModel(cfg["model"], device="cpu", compute_type="int8")
                    except Exception as e2:
                        self.q.put(("error", f"模型載入失敗:{e2}"))
                        self.q.put(("done", None))
                        return
                else:
                    self.q.put(("error", f"模型載入失敗:{e}"))
                    self.q.put(("done", None))
                    return
            self.model_cache[key] = model

        total = len(cfg["files"])
        for idx, path in enumerate(cfg["files"], 1):
            if self.cancel_flag.is_set():
                break
            name = os.path.basename(path)
            self.q.put(("log", f"\n[{idx}/{total}] 開始:{name}"))
            self.q.put(("progress", 0))
            def on_prog(pct, end, dur, nn):
                self.q.put(("progress", pct))
                self.q.put(("status", f"{name}:{int(end)}/{int(dur)} 秒,{nn} 段"))
            try:
                try:
                    n, changed = transcribe_file_core(
                        model, path, language, cfg["prompt"], cc, rules,
                        on_progress=on_prog, is_cancelled=self.cancel_flag.is_set)
                except Exception as ge:
                    if device == "cuda" and is_gpu_runtime_error(ge):
                        self.q.put(("log", f"  ⚠ GPU 執行失敗,改用 CPU 重跑此檔…({ge})"))
                        cpu_key = (cfg["model"], "cpu", "int8")
                        cmodel = self.model_cache.get(cpu_key)
                        if cmodel is None:
                            cmodel = WhisperModel(cfg["model"], device="cpu", compute_type="int8")
                            self.model_cache[cpu_key] = cmodel
                        n, changed = transcribe_file_core(
                            cmodel, path, language, cfg["prompt"], cc, rules,
                            on_progress=on_prog, is_cancelled=self.cancel_flag.is_set)
                    else:
                        raise
                out = os.path.splitext(path)[0] + ".srt"
                if self.cancel_flag.is_set():
                    self.q.put(("log", f"  已取消(部分輸出):{os.path.basename(out)}"))
                else:
                    if cfg.get("reseg"):
                        try:
                            o, nn = resegment_srt(out)
                            self.q.put(("log", f"  ✂ 斷句:{o} → {nn} 條"))
                        except Exception as re:
                            self.q.put(("log", f"  ⚠ 斷句略過:{re}"))
                    self.q.put(("progress", 100))
                    msg = f"  ✓ 完成:{os.path.basename(out)}（{n} 段"
                    msg += f",校對 {changed} 段)" if rules else ")"
                    self.q.put(("log", msg))
            except Exception as e:
                self.q.put(("log", f"  ✗ 失敗:{name}\n{e}"))
                self.q.put(("log", traceback.format_exc()))

        self.q.put(("done", None))

    # ---------- 佇列輪詢 ----------
    def _poll(self):
        try:
            while True:
                kind, val = self.q.get_nowait()
                if kind == "log":
                    self._logline(val)
                elif kind == "status":
                    self._logline(val, replace_last=True)
                elif kind == "progress":
                    self.pbar["value"] = val
                elif kind == "error":
                    messagebox.showerror(APP_TITLE, val)
                elif kind == "done":
                    self.start_btn.config(state="normal")
                    self.cancel_btn.config(state="disabled")
                    self.pbar["value"] = 0
                    self._logline("── 全部結束 ──")
        except queue.Empty:
            pass
        self.root.after(120, self._poll)

    def _logline(self, s, replace_last=False):
        self.log.config(state="normal")
        if replace_last:
            # 覆蓋最後一行(進度狀態)
            last = self.log.index("end-2l")
            if self.log.get(last, "end-1c").startswith("\r"):
                self.log.delete(last, "end-1c")
        self.log.insert("end", ("\r" if replace_last else "") + s + "\n")
        self.log.see("end")
        self.log.config(state="disabled")


def selftest():
    """驗證(尤其是打包後的)原生相依是否齊全。不需下載模型。"""
    lines = []
    ok = True
    def chk(name, fn):
        nonlocal ok
        try:
            lines.append(f"OK  {name}: {fn()}")
        except Exception as e:
            ok = False
            lines.append(f"FAIL {name}: {e}")
    chk("ctranslate2", lambda: __import__("ctranslate2").__version__)
    chk("cuda_devices", lambda: __import__("ctranslate2").get_cuda_device_count())
    chk("faster_whisper", lambda: __import__("faster_whisper").__version__)
    chk("av(PyAV)", lambda: __import__("av").__version__)
    chk("onnxruntime", lambda: __import__("onnxruntime").__version__)
    chk("tokenizers", lambda: bool(__import__("tokenizers")))
    chk("huggingface_hub", lambda: __import__("huggingface_hub").__version__)
    chk("opencc s2twp", lambda: __import__("opencc").OpenCC("s2twp").convert("简体测试"))
    chk("tkinterdnd2", lambda: HAS_DND)
    import os as _os
    fa = _os.path.join(_os.path.dirname(__import__("faster_whisper").__file__), "assets", "silero_vad_v6.onnx")
    chk("VAD asset", lambda: _os.path.isfile(fa))
    text = "\n".join(lines) + ("\n\n== ALL OK ==" if ok else "\n\n== HAS FAILURES ==")
    try:
        with open(_os.path.join(app_dir(), "selftest_result.txt"), "w", encoding="utf-8") as f:
            f.write(text)
    except Exception:
        pass
    print(text)
    return ok


def cli_transcribe(path, device_choice="自動", model_name="large-v3"):
    """命令列轉錄(供測試/自動化):--transcribe <file> [--device GPU|CPU|自動]"""
    from faster_whisper import WhisperModel
    ensure_glossary()
    rules = load_rules()
    try:
        import opencc
        cc = opencc.OpenCC("s2twp")
    except Exception:
        cc = None
    device = pick_device(device_choice)
    compute = "int8"
    print(f"[cli] model={model_name} device={device} compute={compute}", flush=True)
    try:
        model = WhisperModel(model_name, device=device, compute_type=compute)
    except Exception as e:
        print(f"[cli] GPU 載入失敗,改 CPU:{e}", flush=True)
        device = "cpu"; model = WhisperModel(model_name, device="cpu", compute_type="int8")

    def on_prog(pct, end, dur, n):
        print(f"[cli] {int(end)}/{int(dur)}s {n}段 {pct:.0f}%", flush=True)
    try:
        n, changed = transcribe_file_core(model, path, "zh", "", cc, rules, on_progress=on_prog)
    except Exception as ge:
        if device == "cuda" and is_gpu_runtime_error(ge):
            print(f"[cli] GPU 執行失敗,改 CPU 重跑:{ge}", flush=True)
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
            n, changed = transcribe_file_core(model, path, "zh", "", cc, rules, on_progress=on_prog)
        else:
            raise
    reseg = ""
    if "--no-reseg" not in sys.argv:
        try:
            o, nn = resegment_srt(os.path.splitext(path)[0] + ".srt")
            reseg = f" reseg={o}->{nn}"
        except Exception as e:
            reseg = f" reseg-fail={e}"
    result = f"DONE device={device} segments={n} 校對={changed}{reseg} -> {os.path.splitext(path)[0]}.srt"
    print("[cli] " + result, flush=True)
    try:
        with open(os.path.join(app_dir(), "cli_result.txt"), "w", encoding="utf-8") as rf:
            rf.write(result + "\n")
    except Exception:
        pass


def main():
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    if "--transcribe" in sys.argv:
        i = sys.argv.index("--transcribe")
        f = sys.argv[i + 1]
        dev = "自動"
        if "--device" in sys.argv:
            dev = sys.argv[sys.argv.index("--device") + 1]
        cli_transcribe(f, dev)
        sys.exit(0)
    root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
