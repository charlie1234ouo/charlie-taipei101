# Taipei 101 Fireworks / 台北101煙火

![preview](preview.png)

I wanted a New Year's Eve video of Taipei 101 with fireworks, so I made one.
The tower and the fireworks are not drawn images — every bit of them is made of characters from the code itself.

跨年想做一支101放煙火的影片，就自己寫了這個。
畫面裡的101跟煙火不是畫出來的圖，全部都是程式碼的字元拼出來的。

15 seconds, 1080×1920, silent. / 15 秒，1080×1920，無聲。

## How to run / 怎麼跑

1. Click the green **Code** button above → **Download ZIP**
2. Unzip it
3. Double-click `run.bat`

1. 按上面綠色的 **Code** → **Download ZIP**
2. 解壓縮
3. 雙擊 `run.bat`

Wait a bit and the video opens by itself. It's saved in the `out` folder.
The first run downloads what it needs, so you need internet. After that it's fast.

等一下，影片會自己打開，檔案在 `out` 資料夾裡。
第一次跑會下載需要的東西，要有網路，之後就快了。

## Run it manually / 手動跑

If you prefer the terminal: / 想自己打指令的話：

```powershell
winget install --id=astral-sh.uv -e
uv venv --python 3.12
uv pip install -r requirements.txt
uv run render.py taipei101
```

The video lands at `out\formflux_taipei101.mp4`.
影片會出現在 `out\formflux_taipei101.mp4`。

## VS Code panel version / VS Code 面板版

The version with the code panel at the bottom needs ffmpeg:
下面有程式碼面板的那版需要 ffmpeg：

```powershell
winget install --id=Gyan.FFmpeg -e
uv run python make_taipei101_ig.py
```

The panel scrolls through the real code while the tower lights up and the fireworks go off.
面板捲的是真實程式碼，跟著101亮燈、放煙火的階段走。

## Tweak it / 改改看

Want different colors or bigger fireworks? Change the numbers in `episodes/taipei101.py` and run it again. That's how I did it — change a number, look at the picture.

想換顏色或煙火大一點，改 `episodes/taipei101.py` 裡的數字再跑一次就好。我也是這樣邊改邊看的。

<sub>Engine: formflux by Sxnjiq, MIT License. The Taipei 101 episode is mine. / 引擎 formflux by Sxnjiq，MIT 授權。101 這支是我寫的。</sub>
