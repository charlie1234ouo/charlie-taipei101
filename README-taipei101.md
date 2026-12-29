# formflux — Taipei 101 fireworks episode

ASCII/glyph Taipei 101 fireworks animation built on the formflux engine.

- Engine and original episodes: formflux by Sxnjiq (https://github.com/Sxnjiq/formflux), MIT License (see LICENSE).
- New in this copy: episodes/taipei101.py (Taipei 101, 8 bamboo segments, fireworks, 2027 finale) and make_taipei101_ig.py (code-editor panel compositing).

## Run

```powershell
uv venv --python 3.12
uv pip install -r requirements.txt
uv run render.py taipei101 --still 12.8
uv run render.py taipei101
```

Output: out/formflux_taipei101.mp4 (1080x1920, 30fps, 15s, silent).
