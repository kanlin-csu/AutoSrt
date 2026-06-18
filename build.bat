@echo off
REM ========= 打包 自動字幕轉檔校對工具 =========
REM 需求: pip install pyinstaller faster-whisper opencc tkinterdnd2

echo [1/2] PyInstaller 打包(onedir)...
python -m PyInstaller --noconfirm SubtitleTool.spec
if errorlevel 1 goto :err

echo [2/2] 以系統 VC++ runtime 覆蓋,修正 onnxruntime DLL 相容性...
copy /Y "%SystemRoot%\System32\msvcp140.dll"      "dist\SubtitleTool\_internal\" >nul
copy /Y "%SystemRoot%\System32\vcruntime140.dll"  "dist\SubtitleTool\_internal\" >nul
copy /Y "%SystemRoot%\System32\vcruntime140_1.dll" "dist\SubtitleTool\_internal\" >nul
copy /Y "%SystemRoot%\System32\concrt140.dll"     "dist\SubtitleTool\_internal\" >nul

echo.
echo 完成! 程式位於  dist\SubtitleTool\SubtitleTool.exe
echo (可用 SubtitleTool.exe --selftest 驗證相依)
goto :eof

:err
echo 打包失敗,請看上方訊息。
exit /b 1
