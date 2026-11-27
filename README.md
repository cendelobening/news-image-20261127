# THE WORLD TODAY — Friday 27 November 2026

[![make.fun](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/cendelobening/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/cendelobening/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127)

A one-page newspaper front page summing up Friday 27 November 2026, drawn
entirely by `main.py` in pure Python standard library — its own PNG encoder
(zlib + struct) and its own 5x7 bitmap font, no packages, no network, and the
same bytes on every run.

The front page leads with the drone strike in Kuwait that killed two Italian
workers, which Kuwait blamed on an Iranian drone while Tehran denied any
role. Around it: the Thanksgiving storm that forced the first-ever
postponement of the 100th Macy's parade and left 500,000 without power;
Gukesh and Sindarov's marathon draw in Game 3 of the World Chess
Championship; Hamas weighing its response after Israel killed 10 in Gaza;
UK net migration falling to its lowest since 1997; and a French court
ordering Gerard Depardieu to stand trial over an alleged 2018 rape. The
footer ticker adds the ECB picking Hernandez de Cos as president, a tanker
capsizing off Ibiza, the FIFA cyberattack, and Trump's probe into "fake" GDP
figures.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png — 1024x1024, deterministic
```
