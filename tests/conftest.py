import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

FPS = 25
BOYUT = (320, 240)


def video_yaz(yol: Path, kareler, fps=FPS):
    yol.parent.mkdir(parents=True, exist_ok=True)
    # VideoWriter may fail on paths with Turkish characters, write to a plain name first.
    gecici = yol.parent.parent / "_gecici.mp4"
    w = cv2.VideoWriter(str(gecici), cv2.VideoWriter_fourcc(*"mp4v"), fps, BOYUT)
    assert w.isOpened()
    for k in kareler:
        w.write(k)
    w.release()
    gecici.replace(yol)
    return yol


def dama(kare_boyu=16, kayma=0):
    y, x = np.indices((BOYUT[1], BOYUT[0]))
    desen = (((x + kayma) // kare_boyu + y // kare_boyu) % 2 * 255).astype(np.uint8)
    return cv2.cvtColor(desen, cv2.COLOR_GRAY2BGR)


def duz(renk):
    return np.full((BOYUT[1], BOYUT[0], 3), renk, np.uint8)


@pytest.fixture
def klasor(tmp_path):
    k = tmp_path / "ışık şğü"
    k.mkdir()
    return k


@pytest.fixture
def degisen_video(klasor):
    """100 frames, 4 seconds. Every frame differs from the previous one."""
    return video_yaz(klasor / "değişen vídeo.mp4", [dama(16, i * 3) for i in range(100)])


@pytest.fixture
def bulanik_video(klasor):
    """Even frames are sharp, odd frames are very blurry. 40 frames."""
    kareler = []
    for i in range(40):
        k = dama(16, i * 3)
        kareler.append(k if i % 2 == 0 else cv2.GaussianBlur(k, (0, 0), 8))
    return video_yaz(klasor / "bulanık.mp4", kareler)


@pytest.fixture
def duragan_video(klasor):
    return video_yaz(klasor / "durağan.mp4", [dama()] * 50)


@pytest.fixture
def sahneli_video(klasor):
    """Three scenes: red, blue, green. 30 frames each."""
    kareler = [duz((0, 0, 220))] * 30 + [duz((220, 0, 0))] * 30 + [duz((0, 200, 0))] * 30
    return video_yaz(klasor / "sahneler.mp4", kareler)
