# Reviewed batch format

Use UTF-8 JSON. A batch may contain `title`, `topics`, `papers` and `links`. Omit unchanged sections. The CLI adds the new topic names to the library in order. A one-paper batch with zero links is valid. Keep IDs stable when a preprint is published. Use the same library file for successive batches.

```json
{
  "title": "Example collection",
  "topics": ["Sampling"],
  "papers": [
    {
      "id": "example-a",
      "title": "A synthetic sampler study",
      "authors": "Example Group",
      "label": "Group A",
      "year": 2024,
      "topic": "Sampling",
      "importance": 4,
      "reason": "Baseline for the project comparison.",
      "summary": "The study tests whether direct sampling helps a toy model explore both modes. It visits both modes in a run where the local sampler remains in one.",
      "notes": "The result is limited to two modes and one run.",
      "source": "User-provided synthetic example, Figure 1",
      "keywords": ["sampling", "mixing"]
    }
  ],
  "links": []
}
```

This example is fictional. Use only the user's actual collection and authorized sources. Each new paper needs the fields shown except `keywords` and `reason`, which are optional in the file format. Include the reason when assigning a score. Short labels work best on the graph. Use an integer year or `null` if unknown. ID characters are ASCII letters, digits, dots, underscores and hyphens, starting with a letter or digit.

- Optional `doi` (bare), `arxiv` (bare) and `url` (HTTP or HTTPS) identify the source. Prefer a public link to the exact version used. The renderer falls back to arXiv, then DOI. For a private source use a human-readable locator without local paths or access tokens. Add a short note when only an abstract is available. Use plain text, no HTML.
- Use a small set of topic names from the actual research question. Reuse names across batches. Choose one primary topic per paper and use optional keywords for cross-cutting concepts.
- Use importance 5 for the central work or decisive evidence, 4 for a major method or comparison, 3 for directly useful work, 2 for supporting background and 1 for peripheral context. Adjust for explicit user priorities. This score is local to the project and independent of citation counts.
- The title, DOI and arXiv checks catch exact normalized collisions. Investigate title collisions before using a disambiguated title, for example by adding the edition. Near matches require reading. Keep alternative versions in notes when applicable.

## Links

Given another paper with ID `example-b`, both of these records could belong in the same batch.

```json
{
  "links": [
    {
      "from": "example-b",
      "to": "example-a",
      "type": "cite",
      "label": "Baseline sampler",
      "why": "B explicitly reuses A’s local sampler as a baseline.",
      "evidence": "B, Methods §2, reference [4] naming A."
    },
    {
      "from": "example-a",
      "to": "example-b",
      "type": "related",
      "label": "Different evaluation criteria",
      "why": "A measures coverage of two modes. B measures the computational cost of reaching both modes.",
      "evidence": "A, Figure 1 and B, Table 2."
    }
  ]
}
```

All six fields are required. A citation has one direction. A content link is symmetric, so use a single record per pair. Combine multiple points of comparison in its explanation. A pair can carry both kinds. Adding a reverse citation requires its own evidence. Use evidence text with disambiguated author, version and section or reference number where available. Readers can open each paper from the connection panel.

## Updates

- Use a new batch filename for each import. A batch containing `{"papers":[{"id":"example-a","importance":5,"reason":"Now the primary baseline."}]}` works with `--revise`. Links are revised by `type`, `from` and `to`. Omitted fields remain unchanged. Repeating identical input is a no-op. Catch conflicts before using `--revise`.
- The library's `layout` maps each paper ID to an [x, y] pair. The first import may include explicit coordinates. Leave layout to the script on further additions. Browser drags are separate local preferences, visible only in that browser when storage is available.
- The CLI keeps one previous library in `<name>.json.bak` on changed merges. Keep separate backups for longer history. There is no implicit deletion. For a requested removal or retraction, work on a copy, remove only the target records and their orphaned links or coordinates, then run `check` before replacing the original. Rerender after a confirmed change.
- `intake.py` outputs review cues and `issues`. Inspect both. Never pass raw intake output to merge. The scripts check structure and identities. Evidence and scientific relevance require judgment.
