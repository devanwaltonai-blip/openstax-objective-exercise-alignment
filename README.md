# Open Textbook Objective–Exercise Alignment Corpus

**Version 0.3 (pre-release, 11 December 2026).** The text and structure are collected and cleaned. The labels described below are designed and piloted. Two stages of labelling are done (5,247 Saylor Academy exercises, in `runs/`); the rest is planned in stages in the [run book](docs/credit_plan.md). What changed since earlier versions is in the [changelog](CHANGELOG.md). Up to version 0.2 this was the *OpenStax Objective–Exercise Alignment Corpus*; version 0.3 adds a second publisher, so the name no longer fits. The repository keeps its first name.

This dataset pairs the stated learning objectives of open college textbooks with the practice exercises written for the same section. It is built to answer a question instructional designers have mostly studied one course at a time: do the exercises students practise on ask for the thinking the objectives promise?

[Project page](https://devanwaltonai-blip.github.io/openstax-objective-exercise-alignment/) · [Methods and data dictionary](docs/methods.md) · [Sources and licences](docs/sources.md) · [Coverage by book](docs/coverage.md) · [Limits, ethics and privacy](docs/limits_ethics_privacy.md) · [Labelling plan and run book](docs/credit_plan.md) · [Where to submit](docs/venues.md)

## What is in it

| | All | OpenStax | Saylor Academy |
|---|---:|---:|---:|
| Books | 169 | 87 (70 English, 11 Spanish, 6 Polish) | 82 (English) |
| Book sections | 19,838 | 10,184 | 9,654 |
| Stated learning objectives | 38,741 | 19,824 | 18,917 |
| English objectives, not counting copies in other editions | 26,832 | 15,686 | 11,146 |
| Exercises found | 182,003 | 129,600 | 52,403 |
| **Core set: unique English exercises with text** | **101,293** | **68,401** | **32,892** |
| Core exercises with candidate objectives | 100,754 | 67,867 | 32,887 |
| Core exercises with the book's own solution | 46,312 | 37,662 | 8,650 |
| Key terms with the book's definition | 60,996 | 32,074 | 28,922 |

Also in the OpenStax part: 23,789 Spanish and 6,630 Polish unique exercises with text, 25,432 of them linked to the English exercise they were translated from.

Core exercises by discipline:

| Discipline | All | OpenStax | Saylor Academy |
|---|---:|---:|---:|
| Mathematics | 51,179 | 42,523 | 8,656 |
| Physical science | 19,235 | 12,260 | 6,975 |
| Business | 12,692 | 3,324 | 9,368 |
| Social science | 7,020 | 2,864 | 4,156 |
| Humanities | 4,709 | 2,888 | 1,821 |
| Life science | 4,410 | 4,410 | 0 |
| Computing | 1,157 | 127 | 1,030 |
| College success | 595 | 0 | 595 |
| Health | 296 | 5 | 291 |

Everything comes from public source files at fixed commits: OpenStax's textbook repositories and Saylor Academy's archive of openly licensed textbooks from 2012 (see [sources](docs/sources.md)). There is no student data and no personal data in the dataset.

## Files

| File | Rows | One row is |
|---|---:|---|
| `data/v0.3/books.csv` | 169 | a book, with publisher, licence, source commit and attribution line |
| `data/v0.3/sections.jsonl.gz` | 19,838 | a section of a book, with its place in the chapter and its size |
| `data/v0.3/objectives.jsonl.gz` | 38,741 | a stated learning objective, with where the book states it and a leading-verb baseline code |
| `data/v0.3/items.jsonl.gz` | 182,003 | an exercise, with text, solution, placement, format, licence, duplicate group, candidate objectives, translation links and a word-overlap baseline |
| `data/v0.3/key_terms.jsonl.gz` | 60,996 | a glossary term with the book's own definition |
| `data/v0.3/annotation_queue.jsonl.gz` | 101,293 | a core exercise with its candidate objectives, ready for labelling |
| `data/v0.3/sample_items.csv` | 405 | a small sample to open in a spreadsheet |
| `data/v0.3/stats.json` | | the counts quoted on this page |
| `data/v0.1/`, `data/v0.2/` | | earlier versions, kept for reference |
| `data/source_manifest.json` | 53 | an OpenStax source repository, with commit, date and licence file |
| `data/source_manifest_saylor.json` | 91 | a Saylor Academy source repository, with commit and date |
| `gold/` | 840 + 421 | blank coder sheets for the human validation sample (600 + 300 OpenStax, 240 + 121 Saylor Academy) |
| `runs/pilot-insession/` | 120 | the two-coder pilot and its agreement report |

```python
import gzip, json

def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]

rows = read("data/v0.3/items.jsonl.gz")
items = [r for r in rows if r["in_core"]]            # English core set; use r["core_set"] == "es" or "pl" for the others
saylor = [r for r in items if r["publisher"] == "Saylor Academy"]
objectives = {o["objective_id"]: o for o in read("data/v0.3/objectives.jsonl.gz")}
ex = items[0]
print(ex["problem_text"])
print(ex["candidate_scope"], [objectives[i]["objective_text"] for i in ex["candidate_objective_ids"]])

# a Spanish exercise beside the English exercise it was translated from
by_id = {r["item_id"]: r for r in rows}
es = next(r for r in rows if r["language"] == "es" and r["translation_of_item_id"])
print(es["problem_text"], "|", by_id[es["translation_of_item_id"]]["problem_text"])
```

## What you can do before any labels exist

- **Coverage and structure.** How many exercises each section offers per objective, where they sit, and how that differs by discipline.
- **Compare publishers.** The same tables hold two publishers with different habits: `publisher` is on every row, so any count can be split.
- **A free alignment baseline.** `lexical_best_objective_id` is the candidate objective whose wording overlaps most with the exercise (TF-IDF cosine). On the 79 pilot exercises (all OpenStax) with two or more candidates it picked the pilot coder's first objective 50 times (63%), against 34% expected by chance and 94% for a second coder. It is a floor for any model to beat.
- **Cross-language work.** 25,432 Spanish and Polish exercises carry the id of the English exercise they were translated from, and 2,983 objectives are linked the same way, so labels made for English can be carried over or tested across languages.
- **Vocabulary.** 60,996 key terms with definitions, tied to their section.

## Labels (planned for v1.0)

Each core exercise gets: cognitive level (revised Bloom, six levels), knowledge type, response format, the objectives it assesses, and how well it aligns with them. Each English objective gets its own cognitive level, knowledge type and a flag for whether it names an observable behaviour. The coding instructions are in `pipeline/codebook_prompt.md` and `pipeline/codebook_objectives_prompt.md`, and the same instructions go to the language models and to the human coders.

A pilot on 120 exercises from 21 books, coded twice independently with the first version of the instructions, reached Cohen's kappa 0.94 for cognitive level (0.98 quadratic-weighted, every disagreement within one level), 0.97 for knowledge type, 0.98 for format and 0.87 for alignment. Both pilot coders were runs of the same AI model, so this shows the instructions are consistent, not that the labels are valid. The pilot used OpenStax exercises only. Validity rests on the human-coded sample in `gold/`, which is not coded yet.

The labelling itself runs in stages, by AI model sessions inside the Claude Duet app. Stage 1 (11 December 2026) coded the 240 Saylor Academy validation exercises twice with the current instructions: kappa 0.91 for cognitive level, 0.92 for knowledge type, 0.91 for format and 0.76 for alignment, again between two sessions of one model. The labels are in `runs/inapp-stage1-saylor-validation/`. Stage 2 (same day) labelled 5,007 more Saylor Academy exercises, every exercise of 528 sections drawn at random within 31 subjects; algebra and precalculus makes up 45% of them because its sections are large. A random tenth coded twice (502 exercises, which by its drawing rule contains no algebra) reached kappa 0.87 for cognitive level, 0.88 for knowledge type, 0.93 for format and 0.73 for alignment; a further 230 algebra exercises coded twice agreed on cognitive level for all but one. The labels and the sample design are in `runs/inapp-stage2-saylor-sections/`. These label files are not yet merged into `data/`. Labelling of OpenStax exercises is on hold while OpenStax's guidance on use with AI tools is settled; see the [run book](docs/credit_plan.md).

## Rebuild it

```bash
# OpenStax
python3 pipeline/01_fetch_sources.py --repos pipeline/repos.txt --dest /tmp/openstax-src --manifest data/source_manifest.json
python3 pipeline/02_parse_books.py --src /tmp/openstax-src --manifest data/source_manifest.json --out /tmp/parsed-openstax
# Saylor Academy (HTML pages only; needs `pip install lxml`)
python3 pipeline/01_fetch_sources.py --repos pipeline/repos_saylor.txt --dest /tmp/saylor-src --manifest data/source_manifest_saylor.json --patterns '/*.html' '/README.md'
python3 pipeline/02b_parse_saylor.py --src /tmp/saylor-src --manifest data/source_manifest_saylor.json --out /tmp/parsed-saylor
# both
python3 pipeline/03_build_dataset.py --parsed /tmp/parsed-openstax /tmp/parsed-saylor --out data/v0.3
python3 pipeline/07_report_tables.py --data data/v0.3 --docs docs
```

Steps 1 to 3 need Python 3, git and, for the Saylor Academy pages, the `lxml` package. They cost nothing. Step 4 is the labelling: `pipeline/04_annotate.py prepare` builds the requests for free, and `pipeline/04b_inapp_labels.py` packs and checks them for coding in stages; read the [run book](docs/credit_plan.md) first.

## Licence and attribution

The exercise and objective text is the work of the books' publishers and authors. Each row carries its licence: 72 OpenStax books are under CC BY-NC-SA 4.0 and 15 under CC BY 4.0; all 82 Saylor Academy books are under CC BY-NC-SA 3.0. Because most of the text is share-alike and non-commercial, the dataset as a whole is released under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), which the 3.0 licence allows for adaptations. `books.csv` has a ready attribution line for every book.

- **OpenStax rows:** credit OpenStax, name the book and link to its free version. Commercial use of the NC-licensed text needs OpenStax's permission, and OpenStax says its books may not be used to train large language models without its permission.
- **Saylor Academy rows:** each book's licence page says it "was adapted by Saylor Academy under a Creative Commons Attribution-NonCommercial-ShareAlike 3.0 License without attribution as requested by the work's original creator or licensor", and asks to be cited as "Publisher: Saylor Academy, Year Published: 2012". Credit them that way. This dataset does not name the original publisher or authors of those books, and reuse should not add those names.

See [LICENSE.md](LICENSE.md).

This project is not affiliated with or endorsed by OpenStax, Rice University or Saylor Academy.
