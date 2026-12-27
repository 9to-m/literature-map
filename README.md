# Literature Map

A Codex skill for building an interactive map of the papers you read. Add papers over time, follow citations and compare methods without losing your notes or rearranging the whole map.

Select a circle to read a paper’s findings. Select a line to see what connects two papers and where to check the evidence.

![Neural quantum states map with Czischek et al. selected and the findings, source and reading notes open on the right](examples/preview.png)

**[Download the interactive demo](examples/demo.html?raw=1)** · [Read all 11 summaries](examples/demo.md) · [See what one new paper adds](examples/addition.json)

Save `demo.html` and open it in a browser. The map, notes and search work offline. You only need an internet connection to follow external links to the papers.

## Explore the example

**Can a small set of measurements speed up the search for a ground state?**

The example covers 11 papers on neural quantum states, with 18 direct citations and 6 thematic links. It includes selected connections relevant to this question. Other citations may exist.

1. Search for **Czischek**. Read how simulated measurements affected training, then follow the source link to check the figure in the version used.
2. Select **Citations** and click the solid arrow from Czischek to Hibat-Allah. The panel shows where the citation appears and how the authors use the earlier work.
3. Select **Thematic** and click the dashed line between the same papers. Compare the training objectives and how each study measures success.
4. Open **Summaries** to read by topic. Choose **View on map** to return to any paper.

| On the map | Meaning |
| --- | --- |
| Circle colour | Primary research topic |
| Circle size | Importance to your research question, from 1 to 5 |
| Solid arrow | A direct citation, pointing towards the cited paper |
| Dashed line | A shared question, method or result, with evidence from both papers |

Drag the background to pan, scroll or pinch to zoom, and drag a circle to move it. Press `/` to search and `Esc` to go back. Your browser remembers manual adjustments when local storage is available. Use **Reset layout** to restore the saved positions.

## Use the skill in Codex

Download or clone this repository. Put the folder containing `SKILL.md` in your Codex skills directory and name it `literature-map`. The usual path is `~/.codex/skills/literature-map/SKILL.md`. If you set `CODEX_HOME`, use `$CODEX_HOME/skills/literature-map/SKILL.md`. Restart Codex and open your research project.

### Build your first map

```text
$literature-map Build a map from these PDFs. Which training difficulties
can autoregressive sampling resolve? Summarise each paper’s question and
findings in one paragraph, give source locations and export the map and summaries.
```

### Add papers to the same collection

```text
$literature-map Add the papers in paper-library/inbox/ to my existing collection.
Keep my notes and importance ratings. Check for citations in both directions
between new and existing papers. Explain any thematic links with evidence.
```

You can also supply BibTeX entries, DOIs, arXiv IDs or links to papers. Each request processes the materials you specify. The skill does not monitor folders in the background.

Codex reads the sources, writes the notes and evaluates connections. The scripts extract possible matches, detect duplicates, merge reviewed records and render the map. New notes are in English by default. You can request another language. Abstract-only summaries are labelled, and papers can stay unconnected until there is enough evidence.

### Files in your research project

| File | What it contains |
| --- | --- |
| `paper-library/library.json` | The collection and saved coordinates for your next update |
| `paper-library/library.html` | The offline interactive map with complete reading notes |
| `paper-library/library.md` | Paper summaries and sources grouped by topic |
| `paper-library/library.json.bak` | The previous collection before the most recent merge that changed it |

**Keep personal collections separate from the public repository.** The HTML file includes every note, even when a panel is closed. Review sources, notes and private links before sharing. The example contains original summaries, explanations and public links. It includes no paper PDFs.

## Reproduce the demo without Codex

Run these commands from the repository root with Python 3.10 or later. Merging and rendering use the Python standard library and need no API key. Use `python3` if that is the Python command on your system.

```sh
python scripts/atlas.py merge scratch/library.json examples/first.json
python scripts/atlas.py render scratch/library.json -o scratch/before.html
python scripts/atlas.py merge scratch/library.json examples/addition.json --dry-run
python scripts/atlas.py merge scratch/library.json examples/addition.json
python scripts/atlas.py check scratch/library.json
python scripts/atlas.py render scratch/library.json
```

Open `scratch/before.html` and `scratch/library.html` side by side. The first batch contains 10 papers and 18 links. The second adds one paper, four citations and two thematic links. The original coordinates stay fixed. Merging the same batch again leaves the counts unchanged.

### Collect leads for review

```sh
python scripts/intake.py arXiv:2203.04988v2 --library scratch/library.json
```

Replace the identifier with a local file or directory to process your own material. PDF extraction uses Poppler’s `pdftotext` or the optional `pypdf` package, available with `python -m pip install pypdf`. Scanned documents need a text layer or separate OCR. The BibTeX parser handles common literal fields.

The intake script makes no network requests. Inspect the candidates and any reading issues, then prepare a [reviewed batch](references/format.md) before merging.

## Maintenance and tests

- The [record format](references/format.md) documents fields, citation direction, thematic links, evidence and partial revisions. Preview changes with `--dry-run` and use `--revise` for intentional edits. The CLI keeps one previous version.
- Run `python -m unittest discover -s tests` for offline tests. Tests that require a PDF reader are skipped if no supported reader is available.
- For browser tests, install Node.js, Playwright and Chromium, then run `node tests/browser.cjs`. Set `CHROME_PATH` to select a local Chrome executable. The test opens every paper and link in the demo and checks filtering, search, dragging, zooming, summaries, mobile layouts and offline loading.
