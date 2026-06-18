# -*- mode: python ; coding: utf-8 -*-
# 精簡 CPU 版:不打包 cuBLAS(GPU 會自動退回 CPU)
import os
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for pkg in ['faster_whisper', 'ctranslate2', 'onnxruntime', 'av',
            'tokenizers', 'opencc', 'tkinterdnd2', 'huggingface_hub']:
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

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
    exclude_binaries=True,
    name='SubtitleTool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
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
    name='SubtitleTool-CPU',
)
