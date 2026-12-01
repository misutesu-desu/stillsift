# Kare Ayırıcı

[Türkçe](README.md)

A Windows app that splits a video into frames and saves them to a folder. You don't have to take every frame: pick a number of frames per second, a total count, or one frame per scene. It can skip blurry and duplicate frames, and pick the sharpest frame of each interval.

Everything runs on your computer. Videos are never uploaded.

## Download

Get `KareAyirici.exe` from the [Releases](../../releases/latest) page and run it. No installation needed.

Windows SmartScreen may warn about unsigned apps. Click More info, then Run anyway.

## Features

- Queue several videos and process them in one go. Drag and drop videos onto the window.
- Process only part of a video by setting a start and end time.
- Selection modes:
  - **All:** every frame.
  - **Every Nth:** for example one frame out of every 10.
  - **N per second:** independent of the video frame rate, for example 2 frames per second.
  - **N in total:** splits the range into N equal parts and takes one frame from each.
  - **On scene change:** counts a new scene when the picture changes noticeably and takes one frame per scene.
- **Sharpest frame of each interval:** instead of the frame at that exact moment, takes the sharpest frame in the interval. Handy for datasets and photogrammetry.
- **Skip blurry frames:** frames with a sharpness score below the threshold are not written. The median sharpness of the selected video is shown under the preview, so you can set the threshold from it.
- **Skip similar frames:** frames that look almost the same as the previously written frame are not written. Saves you from hundreds of copies in static scenes.
- PNG, JPG or WebP, with optional downscaling of the longest side.
- File name template with `{video}`, `{kare}` for frame number, `{zaman}` for timestamp and `{sira}` for output order. `{video}_{zaman}` gives `holiday_00-01-04-920.png`.
- Writes file name, frame number, time and sharpness score of every frame to `_kareler.csv`.
- Builds a single grid image named `_kontak.jpg` from the selected frames.
- Turkish and English interface, light and dark theme. Settings are remembered.

By default frames go to a `videoname_kareler` folder next to the video. You can pick another root folder in the Output section.

## How sharpness and similarity are measured

The sharpness score is the variance of the Laplacian of the frame, converted to gray and scaled to 640 pixels wide. Frames with crisp edges score high, blurry frames score low. The score depends on the content, so there is no single right threshold. That is why the app samples 12 frames from the selected video and shows the median score.

For similarity, each frame gets a 64 bit difference hash. The number of differing bits between two hashes tells how different the frames are. The default of 6 skips near-identical frames. Larger numbers also skip frames that are less alike.

## Run from source

Requires Python 3.9 or newer.

```
git clone <repository url>
cd kare-ayirici
pip install ".[dnd]"
kare-ayirici
```

To try it without installing, run `pip install opencv-python-headless numpy tkinterdnd2` and then `python calistir.py`.

## Tests

```
pip install ".[test,dnd]"
pytest
```

## Building the exe

```
pip install ".[build]"
python tools/derle.py
```

The output is `dist/KareAyirici.exe`. Pushing a tag like `v1.2.0` makes GitHub Actions run the same build and attach the exe to the release. The tag must match the version in `src/kare_ayirici/__init__.py`.

## License

MIT
