# OpenStax Objective–Exercise Alignment Corpus

**Version 0.1 (pre-release, 11 December 2026).** The text and structure are collected and cleaned. The labels described below are designed, piloted and costed, and have not been run yet.

This dataset pairs the stated learning objectives of open college textbooks with the practice exercises written for the same section. It is built to answer a question instructional designers have mostly studied one course at a time: do the exercises students practise on ask for the thinking the objectives promise?

[Project page](https://devanwaltonai-blip.github.io/openstax-objective-exercise-alignment/) · [Methods and data dictionary](docs/methods.md) · [Sources and licences](docs/sources.md) · [Coverage by book](docs/coverage.md) · [Limits, ethics and privacy](docs/limits_ethics_privacy.md) · [Labelling budget and run book](docs/credit_plan.md) · [Where to submit](docs/venues.md)

## What is in it

| | Count |
|---|---:|
| Books (70 English, 11 Spanish, 6 Polish) | 87 |
| Book sections | 10,184 |
| Stated learning objectives (14,158 English) | 17,285 |
| Exercises found (97,512 English) | 129,600 |
| **Core set: unique English exercises with text** | **68,457** |
| Core exercises in a section that states objectives | 59,192 |
| Core exercises with the book's own solution | 37,691 |

Core exercises by discipline: mathematics 42,575; physical science 12,264; life science 4,410; business 3,324; humanities 2,888; social science 2,864; computing 127; health 5.

Everything comes from the public source files of OpenStax textbooks at fixed commits (see [sources](docs/sources.md)). There is no student data and no personal data in the dataset.

## Files

| File | Rows | One row is |
|---|---:|---|
| `data/v0.1/books.csv` | 87 | a book, with licence, source commit and attribution line |
| `data/v0.1/sections.jsonl.gz` | 10,184 | a section of a book, with its place in the chapter |
| `data/v0.1/objectives.jsonl.gz` | 17,285 | a stated learning objective, with a leading-verb baseline code |
| `data/v0.1/items.jsonl.gz` | 129,600 | an exercise, with text, solution, placement, format, licence and duplicate group |
| `data/v0.1/annotation_queue.jsonl.gz` | 68,457 | a core exercise with its section's objectives, ready for labelling |
| `data/v0.1/sample_items.csv` | 227 | a small sample to open in a spreadsheet |
| `data/v0.1/stats.json` | | the counts quoted on this page |
| `data/source_manifest.json` | 53 | a source repository, with commit, date and licence file |
| `gold/` | 600 + 302 | blank coder sheets for the human validation sample |
| `runs/pilot-insession/` | 120 | the two-coder pilot and its agreement report |

```python
import gzip, json

def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]

items = [r for r in read("data/v0.1/items.jsonl.gz") if r["in_core"]]
objectives = {o["objective_id"]: o for o in read("data/v0.1/objectives.jsonl.gz")}
ex = items[0]
print(ex["problem_text"])
print([objectives[i]["objective_text"] for i in ex["candidate_objective_ids"]])
```

## Labels (planned for v1.0)

Each core exercise gets: cognitive level (revised Bloom, six levels), knowledge type, response format, the objectives it assesses, and how well it aligns with them. Each English objective gets its own cognitive level, knowledge type and a flag for whether it names an observable behaviour. The coding instructions are in `pipeline/codebook_prompt.md` and `pipeline/codebook_objectives_prompt.md`, and the same instructions go to the language models and to the human coders.

A pilot on 120 exercises from 21 books, coded twice independently with the first version of the instructions, reached Cohen's kappa 0.94 for cognitive level (0.98 quadratic-weighted, every disagreement within one level), 0.97 for knowledge type, 0.98 for format and 0.87 for alignment. Both pilot coders were runs of the same AI model, so this shows the instructions are consistent, not that the labels are valid. Validity rests on the human-coded sample in `gold/`, which is not coded yet.

## Rebuild it

```bash
python3 pipeline/01_fetch_sources.py --repos pipeline/repos.txt --dest /tmp/openstax-src --manifest data/source_manifest.json
python3 pipeline/02_parse_books.py --src /tmp/openstax-src --manifest data/source_manifest.json --out /tmp/parsed
python3 pipeline/03_build_dataset.py --parsed /tmp/parsed --out data/v0.1
python3 pipeline/07_report_tables.py --data data/v0.1 --docs docs
```

Steps 1 to 3 need only Python 3 and git, and cost nothing. Step 4 (`pipeline/04_annotate.py`) is the labelling step that spends API credits; read the [run book](docs/credit_plan.md) first.

## Licence and attribution

The exercise and objective text is the work of OpenStax and its authors. 72 of the 87 books are under CC BY-NC-SA 4.0 and 15 under CC BY 4.0; each row carries its licence. Because most of the text is share-alike and non-commercial, the dataset as a whole is released under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). If you reuse it, credit OpenStax, name the book and link to its free version; `books.csv` has a ready attribution line for every book. Commercial use of the NC-licensed text needs OpenStax's permission. See [LICENSE.md](LICENSE.md).

This project is not affiliated with or endorsed by OpenStax or Rice University.
