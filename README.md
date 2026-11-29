# decisionlog

**A troubleshooting decision journal.** Most people remember the fix. This remembers the *reasoning* — and the mistakes you keep repeating.

A single-file Python CLI plus a web dashboard. No database, no backend, no dependencies.

---

## Why this exists

IT support work is mostly decision-making under uncertainty. You observe a symptom, pick a hypothesis, take an action, and interpret the result. But nobody writes that chain down — so you never notice that, for example, you reach for "PSU" first in three out of four power cases and it's *never* been the PSU.

`decisionlog` logs each step:

```
symptom → hypothesis → action → outcome → confidence (1–5)
```

Then it shows you your **failure signature**: the wrong guess you keep making, and the hypothesis that's actually reliable.

---

## Install / run

```bash
git clone https://github.com/hxxrith/decisionlog.git
cd decisionlog
python decisionlog.py --help
```

Python 3.8+, standard library only. Data lives at `~/.decisionlog.json` by default; override with `--file`.

---

## Usage

```bash
# start a case
python decisionlog.py new
? Symptom: PC shuts down by itself while gaming
? Environment (PC/server/network) [pc]: pc

# log what you tried (repeat until solved)
python decisionlog.py act
? Hypothesis: PSU insufficient wattage
? Action: swapped PSU 550W -> 750W
? Outcome: still shuts down
? Was this hypothesis correct? (y/n) [n]: n
? Confidence (1-5) [3]: 4
? Solved? (y/n) [n]: n

# inspect
python decisionlog.py list
python decisionlog.py stats
python decisionlog.py signature

# export for the dashboard
python decisionlog.py export --output data.json
```

Then open `index.html` in a browser (or deploy it to GitHub Pages) and load the exported `data.json`.

---

## Example — real output

```
$ python decisionlog.py signature

Your troubleshooting fingerprint

Most common WRONG first guess:
  ⚠ 3×  PSU insufficient wattage
  ⚠ 2×  failed drive

Most reliable hypothesis:
  ✓ 3×  CPU thermal throttling
  ✓ 1×  loose cable
```

The included [`example.json`](example.json) has six cases so the dashboard shows something immediately.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=flat&logo=html5&logoColor=white" />
  <img src="https://img.shields.io/badge/no%20dependencies-4ade80?style=flat" />
</p>

---

## Project structure

```
decisionlog/
├── decisionlog.py   # CLI — new, act, list, stats, signature, export
├── index.html       # dashboard — stats, fingerprint, case history
├── example.json     # sample data (6 troubleshooting cases)
├── LICENSE          # MIT
└── README.md
```

---

## Roadmap

- [ ] `tag` cases by hardware subsystem for per-category signatures
- [ ] Time-to-solve trend over weeks
- [ ] Import from Markdown notes
- [ ] Confidence calibration chart (are you over/under-confident?)

---

## Author

**Ahmad Haarith** — IT student.
[@hxxrith](https://github.com/hxxrith) · [quizcit](https://github.com/hxxrith/quizcit)

## License

MIT — see [LICENSE](LICENSE).
