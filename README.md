# The World Today — Friday 27 November 2026

[![news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/Hasanrdp/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/Hasanrdp/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

A one-page newspaper front page that sums up the world's news of
**Friday 27 November 2026** in a single image, built for the
[make.fun news-image-20261127 bounty](https://make.fun/bounty/news-image-20261127).

## The image

- **Lead story:** the Thanksgiving nor'easter that forced the first
  weather postponement in the 100-year history of Macy's Thanksgiving
  Day Parade — drawn as a giant striped balloon over the New York
  skyline in slanting rain.
- **48 stories from 10 regions** (North America, Europe, Middle East,
  Asia, Africa, Latin America, Pacific, Business, Science & Tech,
  Sport & Culture), each dated **27 NOV** with its own drawn scene or
  pictogram: the EU summit wrestling over a €45bn Ukraine loan in
  Brussels, the Steelers cutting Aaron Rodgers hours before Mason
  Rudolph starts against Denver, nine-metre waves on the California
  coast, seven killed in Gaza City strikes, and 44 more.
- **How sure:** every story is marked `v` (confirmed by wire reports
  read this morning — Reuters, AP, CNN, USA Today) or `o` (reported
  today, unconfirmed). Nothing is presented as fact that was not
  reported on 27 November 2026 in some time zone.

## The program

`main.py` (Python 3, standard library only) draws every pixel itself:
a 5×7 bitmap font, a small canvas with rectangles, lines, circles,
ellipses and polygons, and five hand-drawn scenes. No fonts, no image
files, no network. Running it twice writes byte-identical output, and
the program checks its own output against a pinned SHA-256 and byte
count before reporting success.

```
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# wrote out/entry.png (45947 bytes)
# sha256=b701e1bf363c5ae6d3d2b9383438c502bd35870ae9b08b9cdecf161411a37070
# verified: output matches the pinned hash and size
```

The image is a whole 1024×1024 PNG of 45,947 bytes — inside the
1 MiB limit. The repository also holds `entry.png`, the exact output
of the program, for reference.
