# Kare Ayırıcı

A Windows app that splits videos into frames. You pick what gets saved: every frame, a few per second, a fixed total, or one per scene. It can skip blurry frames and near-duplicates, and pick the sharpest frame out of each interval.

Everything runs locally. Nothing is uploaded.

[Website](https://misutesu.com/kare-ayirici/) · [Download](../../releases/latest) · [Türkçe](README.tr.md)

## Download

Grab `KareAyirici.exe` from the [latest release](../../releases/latest). It's a single file, no installer.

The exe isn't code signed, so SmartScreen will probably warn you the first time. Click More info, then Run anyway. If you'd rather not trust a binary, see [Run from source](#run-from-source).

## What it does

Add one video or a whole folder, drag and drop works. Set a start and end time if you only need part of it. Then choose how frames are picked:

| Mode | What you get |
|---|---|
| All | Every frame |
| Every Nth | One frame out of every N |
| N per second | N frames per second of video, whatever the frame rate |
| N in total | The range split into N equal parts, one frame from each |
| On scene change | One frame each time the picture changes noticeably |

Two options make the result a lot more usable:

- **Sharpest of each interval.** Instead of the frame that happens to land on the timestamp, it takes the sharpest one in that interval. If you ask for 300 frames from a shaky drone clip, you get the 300 least blurry ones, spread evenly.
- **Skip blurry and similar frames.** A sharpness threshold drops motion blur. A similarity check drops frames that look almost the same as the last one written, which matters a lot for talking heads and static shots.

Output can be PNG, JPG or WebP, optionally downscaled. File names come from a template like `{video}_{zaman}`, which gives `holiday_00-01-04-920.png`. The fields are Turkish: `{kare}` is the frame number, `{zaman}` the timestamp, `{sira}` the output order. You can also get a CSV with the frame number, time and sharpness score of every saved frame, and a contact sheet with a grid of the results.

Frames go into a `videoname_kareler` folder next to each video unless you pick another location.

The interface is English by default and can be switched to Turkish. There's a light and a dark theme, and settings are remembered between runs.

## How the scores work

Sharpness is the variance of the Laplacian on a grayscale copy of the frame scaled to 640 px wide. Crisp edges give high values, blur gives low ones. The number depends a lot on the footage, so there's no universal threshold. When you select a video the app samples 12 frames and shows the median, so you have something to compare against.

Similarity uses a 64-bit difference hash. The setting is how many bits two frames must differ by to both be kept. The default of 6 only drops near-identical frames.

## Who it's for

Building a LoRA or other training dataset from long videos, without wading through thousands of near-identical images. Picking input frames for photogrammetry or Gaussian splatting. Reference boards, thumbnails, or just grabbing stills from a home video.

## Run from source

Needs Python 3.9 or newer.

```
git clone https://github.com/misutesu-desu/kare-ayirici
cd kare-ayirici
pip install ".[dnd]"
kare-ayirici
```

To try it without installing: `pip install opencv-python-headless numpy tkinterdnd2`, then `python calistir.py`.

Run the tests with `pip install ".[test,dnd]"` and `pytest`. Build the exe yourself with `pip install ".[build]"` and `python tools/derle.py`. Pushing a `v*` tag makes GitHub Actions build the exe and attach it to a release.

## Support

Kare Ayırıcı is free and will stay that way. If it saved you an afternoon of scrubbing through footage, [sponsoring me on GitHub](https://github.com/sponsors/misutesu-desu) is the best way to keep it maintained. Bug reports and feature ideas in [Issues](../../issues) help too.

## License

MIT
