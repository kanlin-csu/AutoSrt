# -*- mode: python ; coding: utf-8 -*-
import os, sysconfig
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for pkg in ['faster_whisper', 'ctranslate2', 'onnxruntime', 'av',
            'tokenizers', 'opencc', 'tkinterdnd2', 'huggingface_hub']:
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# --- 打包 cuBLAS(ctranslate2 GPU 執行期延遲載入需要)---
_sp = sysconfig.get_paths()['purelib']
_cublas = os.path.join(_sp, 'nvidia', 'cublas', 'bin')
for _dll in ('cublas64_12.dll', 'cublasLt64_12.dll'):
    _fp = os.path.join(_cublas, _dll)
    if os.path.exists(_fp):
        binaries.append((_fp, 'ctranslate2'))

# --- 圖示 / 授權檔 ---
for _f in ('app.ico', 'LICENSE', 'NOTICE'):
    if os.path.exists(_f):
        datas.append((_f, '.'))

a = Analysis(
    ['subtitle_app.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=['torch', 'matplotlib', 'scipy', 'pandas'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,   # onedir:原生 DLL 放資料夾,避免 onefile 的 DLL 衝突
    name='SubtitleTool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,           # 正式版:不顯示主控台視窗
    disable_windowed_traceback=False,
    icon='app.ico',
    version='version_info.txt',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='SubtitleTool',
)
