@echo off
chcp 65001 >nul
cd /d %~dp0
echo 準備中...
where uv >nul 2>nul
if errorlevel 1 (
  winget install --id=astral-sh.uv -e
  set "PATH=%USERPROFILE%\.local\bin;%PATH%"
)
if not exist .venv uv venv --python 3.12
uv pip install -r requirements.txt
echo 渲染中，稍等一下...
uv run render.py taipei101
echo 完成！
start "" "out\formflux_taipei101.mp4"
pause
