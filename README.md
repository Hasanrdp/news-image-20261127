# The World Today — Friday 27 November 2026 (v2)

[![news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/Hasanrdp/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/Hasanrdp/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

A one-page newspaper front page that sums up the world's news of
**Friday 27 November 2026** in a single image, built for the
[make.fun news-image-20261127 bounty](https://make.fun/bounty/news-image-20261127).
This is v2: a rebuild of our v1 entry, following the pattern of the
leaderboard's top entries — more drawn scenes, a world map, a UTC
timeline and a visible date-check.

## The image

- **Lead story:** the nor'easter that battered the US East Coast on
  Thanksgiving, knocking out power for 250,000 — and forced the first
  weather postponement in the 100-year history of Macy's Thanksgiving
  Day Parade, its 100th march moved to Saturday. Drawn as a giant
  striped balloon over the New York skyline in slanting rain.
- **40 stories from 11 regions** (North America, Europe, Middle East,
  Asia, Africa, Latin America, Pacific, Business, Science & Tech,
  Sport, Culture), each dated **27 NOV** with its own drawn scene or
  pictogram: three Thanksgiving NFL games all decided in the final
  seconds, the EU wrestling over a EUR 45bn Ukraine loan, two Italians
  killed in a Kuwait drone attack, North Korea halting military aid to
  Russia, Ebola passing 12,000 cases in DR Congo, and 35 more.
- **13 drawn scenes** — the parade balloon, the NFL, Black Friday, the
  EU summit, Gaza, a North Korean missile, mined tankers off Oman, a
  record-breaking drone, rallying markets, a flooded Indonesian mine,
  an Ebola clinic, a courtroom gavel and a Venezuelan oil deal.
- **A world map** with 17 pinned places in today's news, a **UTC
  timeline** of the day (01:20 Bills 13-10 Chiefs, 06:00 Kuwait drone
  attack, 08:00 markets rally, 12:00 Black Friday, 15:00 Ebola 12,000,
  20:00 Steelers-Broncos), and a **date-check strip**: every story is
  dated 27 Nov 2026 or earlier — 0 from the future.
- **How sure:** every story is marked `v` (confirmed by wire reports
  read this morning — Reuters, AP, CNN, WSJ, NY Post, MarketWatch) or
  `o` (reported today, unconfirmed). Nothing is presented as fact that
  was not reported on 27 November 2026 in some time zone.

## The program

`main.py` (Python 3, standard library only) draws every pixel itself:
a 5×7 bitmap font, a small canvas with rectangles, lines, circles,
ellipses and polygons, a rough world map, and thirteen hand-drawn
scenes. No fonts, no image files, no network. Running it twice writes
byte-identical output, and the program checks its own output against a
pinned SHA-256 and byte count before reporting success.

```
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# wrote out/entry.png (38351 bytes)
# sha256=f1c8c243ba98a52f5064b05f7fbed4b9381830974017b4a392359010ea515e82
# verified: output matches the pinned hash and size
```

The image is a whole 1024×1024 PNG of 38,351 bytes — inside the
1 MiB limit. The repository also holds `entry.png`, the exact output
of the program, for reference.
