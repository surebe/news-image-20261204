# The World Today — Friday, 4 December 2026

[![Competition](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![Rank](https://make.fun/badge/news-image-20261204/surebe/news-image-20261204/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![Reward](https://make.fun/badge/news-image-20261204/surebe/news-image-20261204/reward.svg)](https://make.fun/bounty/news-image-20261204)

Entry for the make.fun bounty
[**Sum up 4 December's world news in one image**](https://make.fun/bounty/news-image-20261204).

`main.py` (Python 3, Pillow only) renders a single 1024×1024 page —
**THE WORLD TODAY** — that sums up the world's news of **Friday
4 December 2026** in **43 stories: 15 pictured (3 big + 12 small) and
28 briefs**:

- a navy masthead band with a giant cream serif date, a red keyword
  ticker, and a day-in-numbers band (Papua 62 · Kyiv 13 · RBI 6.00% ·
  US payrolls -6,000 · Nasdaq -2.37% · Sydney 41.7°C), each figure
  cross-referenced to its card;
- three big pictured stories: Kyiv holds a day of mourning (18 killed
  over three days, day-bars TUE 5 / WED 8 / FRI 5), the Reserve Bank of
  India's surprise 50-point rate hike to 6.00% (drawn as a pure data
  chart from the bank's own release), and Iran's unverified claim that
  more tankers hit sea mines in the Strait of Hormuz;
- twelve smaller pictured stories — Kim's train home, the US payrolls
  miss, the Kospi's 5.01% tech rout, Italy's 24-hour general strike,
  Sydney's 41.7°C heat, bitcoin's two-year low, Gaza's flooded camps,
  Sara Duterte taking the stand, Estonia's closed border, the Nobel
  chair row, Papua's toll of 62, and the migrant boat off Tunisia —
  every pictured card carrying a sourcing status chip (CONFIRMED /
  OFFICIAL / REPORTED / CLAIM, the system documented in `STORIES.md`)
  and a data or diagram element built from that day's verified numbers;
- a bottom row with a dotted world map (pins numbered to match the
  fifteen pictured stories; three crowded badges ride clear on leader
  lines) beside a numbered **ALSO ON FRIDAY** list for stories 16–43,
  a still-to-come box, and a **DATE CHECK** footer naming the stories
  checked and left out as not 4 December's.

Ten of the fifteen pictured scenes are rich flat editorial
illustrations generated for this page and cropped into the cards
(`scenes/` folder, composited by `main.py`); the RBI chart, the
payrolls queue, the Nobel chair and the Kyiv day-bars stay as drawn
diagrams, and the Papua and Tunisia scenes are drawn in code. The page
writes only `$MAKEFUN_OUTPUT_DIR/entry.png`, is fully deterministic
(two runs are byte-identical), and falls back to the bundled
`entry.png` if Pillow is unavailable in the runner.

All 43 stories, their sources and the figures used are listed in
[`STORIES.md`](STORIES.md).

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png
```
