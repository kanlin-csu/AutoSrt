# AutoSrt — 自動字幕轉檔校對

把影片／音檔自動轉成**繁體中文字幕(.srt)**,並依**可累積的校對詞庫**自動修正辨識錯字、過長字幕自動斷句。底層使用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper)(Whisper)+ GPU 加速 + [OpenCC](https://github.com/BYVoid/OpenCC)。

> 開發:**H2C 工作室 (H2C Studio)** ・ 授權:**Apache-2.0**

![icon](app_icon_preview.png)

## ⬇️ 下載(免安裝,雙擊即用)

到 **[Releases](https://github.com/kanlin-csu/AutoSrt/releases/latest)** 下載並解壓,雙擊 `SubtitleTool.exe`:

| 版本 | 大小 | 適合 |
|---|---|---|
| **SubtitleTool-GPU.zip** | ~1.1 GB | 有 NVIDIA 顯卡、要快(免裝 CUDA;無卡自動退回 CPU) |
| **SubtitleTool-CPU.zip** | ~117 MB | 下載快、沒顯卡(只用 CPU) |

> 第一次轉檔會自動下載模型(約 3 GB,需網路);未簽章 exe 第一次執行請於 SmartScreen 點「其他資訊 → 仍要執行」。

## 功能

- 🎬 **拖放即用**的桌面 GUI(tkinter),批次處理多檔
- ⚡ **GPU 優先**(CTranslate2 / int8),自動偵測;無 GPU 或載入失敗時**自動退回 CPU**
- 🌏 Whisper 轉錄 → **OpenCC 轉繁體(台灣用語)**
- 📝 **校對詞庫**(`字幕校對詞庫.txt`):`錯誤詞=>正確詞`,逐次累積、越用越準
- ✂️ **過長字幕自動斷句**(依標點切成較短多條,時間軸按字數比例分配)
- 📦 可用 PyInstaller 打包成**單一資料夾執行檔**(內含 GPU 函式庫,免裝 CUDA)

## 使用

### A. 直接執行(已安裝 Python 3.10)

```bash
pip install faster-whisper opencc tkinterdnd2
python subtitle_app.py
```

命令列模式(供測試/自動化):

```bash
python subtitle_app.py --transcribe input.mp4 --device GPU   # GPU / CPU / 自動
python subtitle_app.py --selftest                            # 檢查相依
```

### B. 免安裝執行檔

雙擊 `dist/SubtitleTool/SubtitleTool.exe`。第一次轉檔會自動下載 large-v3 模型(約 3 GB)到 `~/.cache/huggingface`,之後可離線使用。

## 打包

```bat
build.bat
```

`build.bat` 會以 PyInstaller 依 `SubtitleTool.spec` 打包,並把 cuBLAS 與系統 VC++ runtime 一起收入,解決 onnxruntime / GPU 在凍結環境的相依問題。

## 校對詞庫

`字幕校對詞庫.txt` 分三區(通用 / 資安 / 網路攻防),格式:

```
錯誤詞=>正確詞      # 由上而下依序套用,長詞放短詞前面
賬=>帳
網路工坊=>網路攻防
```

處理非該主題的影片時,把對應主題區註解或刪除即可。

## 授權

本專案採 [Apache License 2.0](LICENSE);使用之第三方開源元件見 [NOTICE](NOTICE)。

🤖 部分內容由 [Claude Code](https://claude.com/claude-code) 協助開發。
