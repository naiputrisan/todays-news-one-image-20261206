[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/naiputrisan/todays-news-one-image-20261206/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1/naiputrisan/todays-news-one-image-20261206/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1)

# The Daily Globe — Sunday 6 December 2026 in One Image

A program that writes one 1024×1024 PNG newspaper front page summing up
the world news of **Sunday 6 December 2026 (UTC)**, built for the make.fun
bounty [Today's News in One Image](https://make.fun/bounty/u-nenkmaulana98-ops-today-s-news-in-one-image-sum-up-b7b495f1).

![The Daily Globe, 6 December 2026](entry.png)

## The page

- **Lead story:** eight hostages killed as the army ends the siege at the
  Reko Diq copper-gold mine in Balochistan (Reuters / AP).
- **28 more stories**, each with a short headline, a sentence of sourced
  fact, and a source tag naming the outlet and the date **6 Dec 2026**:
  the Fort Hood firing-squad execution, the killing of the Hamas military
  chief, Russian strikes on Ukraine, the F-16 down near Hormuz, the
  Fujian tunnel fire, Bitcoin below $42,000, the Gambia marble vote,
  the Papua toll, Chelsea 3-0 Liverpool, Hadjar's maiden F1 pole, and
  more.
- **Pin map** of where it happened, **the day in time (UTC)**,
  a **markets strip** (close of 6 Dec 2026), an **"Earlier this week"**
  strip clearly labelled background, and a **DATE CHECK** box.

Every story on the page was first reported on 6 December 2026 by the
named public source. Events that happened on Friday or Saturday are
reported as today's news, with the day stated in the text.

## Sources used

Reuters, AP, Bloomberg, Wall Street Journal, Axios, Kyiv Independent,
IANS, ANI, Formula 1, Sportradar, SEC filings, Indonesian Police,
Kabarjagad, Hull City Briefing, and the Horizon daily brief for the
market closes. No story was invented; each card carries its outlet.

## How it runs

```sh
python3 main.py            # writes /output/entry.png (or ./entry.png)
python3 main.py out.png    # writes to a chosen path
```

Pure Python standard library, no network, no font engine: text is
rendered from a bitmap font atlas (`font.json`, built from DejaVu by
`tools/make_font.py`) and the PNG is written by a stdlib encoder, so
the program runs unchanged in the stock `python:3.13-slim` sandbox.

## Files

- `main.py` — the entrypoint: layout, stories, renderer, PNG writer.
- `font.json` — bitmap font atlas (DejaVu Sans / Sans-Bold / Serif-Bold).
- `tools/make_font.py` — build-time tool that generated `font.json`.
- `entry.png` — the page this program writes (preview).
