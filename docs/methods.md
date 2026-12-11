# Design, methods and data dictionary

## Questions the dataset is built to answer

1. What cognitive demand do the practice exercises of open college textbooks make, by discipline and by where the exercise sits (worked example, in-text check, end-of-section, end-of-chapter)?
2. How often does an exercise ask for the level of thinking its section's objectives state, and in which direction do they miss?
3. Which objectives have no exercise that assesses them?
4. How reliably can language models apply an instructional-design codebook, measured against trained human coders?

## Unit of analysis

The main unit is one **exercise** as printed in a book section, linked to the **objectives** stated for that section. Objectives are a second unit with their own codes. Sections and books give the context.

## Collection

`01_fetch_sources.py` clones each source repository at its current commit and records the commit. `02_parse_books.py` reads every book's table of contents and every section file and writes four tables. It uses only the Python standard library.

- **Objectives** come from the section's abstract list or from a section marked as learning objectives. The stem ("By the end of this section, you will be able to") is dropped.
- **Exercises** are the `exercise` elements of the source: the problem, the solution where the book gives one, and any commentary. Mathematics is turned into linear text, images into `[image: alt text]`, lettered parts into `(a) … (b) …`.
- **Shared instructions.** Many exercises, mostly in mathematics, take their instruction from a line printed above a run of exercises ("For the following exercises, solve…"). The nearest such line is stored in `instruction_text`. For a small share of items the line belongs to an earlier exercise instead (see limits).
- **Placement** (`role`) is read from the class of the enclosing section or note: worked example, in-text check, end-of-section practice, end-of-chapter practice, chapter review, other.
- **Format** (`format_rule`) is a rule-based first guess: multiple choice, true/false, fill in the blank, open response.

`03_build_dataset.py` adds the discipline and subject of each book, the licence of each row, chapter position, candidate objectives (all objectives of the exercise's section), duplicate groups and the core flag. It also gives every English objective a leading-verb code as a free baseline.

- **Duplicates.** The same exercise often appears in several books (editions, bundles) or twice in one book. Exercises with the same normalised instruction and problem text share a `dup_group`; one per group is the representative.
- **Core set.** English, text present in the source, group representative: 68,457 exercises. 10,538 further English exercises are duplicates of these, and 18,518 rows across all languages are placeholders with no text.

The parser ran over all 53 repositories with no parse errors.

## Labels

### Exercises (`pipeline/codebook_prompt.md`)

| Field | Values |
|---|---|
| `bloom` | remember, understand, apply, analyze, evaluate, create (Anderson & Krathwohl 2001); the highest process the exercise requires |
| `knowledge` | factual, conceptual, procedural, metacognitive |
| `format` | multiple_choice, true_false, fill_in_blank, matching, numeric_or_symbolic, short_text, extended_text, graph_or_diagram, proof_or_derivation, code, other |
| `objectives` | numbers of the section's objectives the exercise assesses |
| `alignment` | direct, partial, none, no_objectives |
| `needs_missing_material` | true if a figure, table, data set or earlier exercise needed to judge it is not shown |
| `confidence`, `note` | the coder's confidence in the Bloom code and a reason of at most 15 words |

### Objectives (`pipeline/codebook_objectives_prompt.md`)

| Field | Values |
|---|---|
| `bloom`, `knowledge` | as above, for the behaviour the objective names |
| `measurable` | false if it names only an inner state ("understand", "appreciate") or a topic |
| `compound` | true if it names two or more behaviours or pieces of content needing separate assessment |
| `form` | behaviour, question, topic |

### Procedure

1. **Model labelling.** `04_annotate.py` sends one section at a time (its objectives and up to eight of its exercises) with the codebook as instructions and a fixed output schema. Runs are planned with two different models over the whole core set so that every label has an agreement score, plus a repeat of a subset with the same model for test-retest stability. Items where the two models differ are re-coded at higher effort and flagged.
2. **Human validation.** `05_gold_sample.py` drew 600 core exercises and 302 objectives, stratified by discipline with square-root allocation (so mathematics, 62% of the core set, takes 37% of the sample), one exercise per section. Two people code them independently from the same codebook, disagreements are settled by discussion, and the settled codes are the reference. The 120 pilot exercises are excluded because they shaped the codebook. Sampling weights are in the key files.
3. **Reporting.** `06_agreement.py` gives raw agreement and Cohen's kappa per field, quadratic-weighted kappa for the ordered Bloom scale, and set overlap for the objective links. The paper should report human–human, model–human and model–model agreement, by discipline.
4. **Structural checks.** Objective numbers returned by a coder must exist in the section; every exercise in a request must come back exactly once; refusals and truncated outputs are logged and re-queued.

### Pilot (11 December 2026)

Two independent passes of the same AI model coded 120 exercises from 21 sections in 21 repositories with version 0.1 of the codebook. Files: `runs/pilot-insession/`.

| Field | Raw agreement | Cohen's kappa |
|---|---:|---:|
| Bloom level | 0.958 | 0.938 (quadratic-weighted 0.977; all within one level) |
| Knowledge type | 0.983 | 0.973 |
| Format | 0.983 | 0.975 |
| Alignment | 0.908 | 0.867 |
| Objective links | 0.942 exact match | mean Jaccard 0.95 |

The five Bloom disagreements were remember/understand (3) and understand/apply (2). The coders' notes on unclear cases led to the current codebook: rules for "explain why" questions when the section text is not shown, for classifying a case against a definition, for direct versus partial alignment, for cut-off text and mismatched image descriptions, and for format edge cases. The pilot's version of the codebook is kept beside its results. Same-model agreement overstates reliability; it does not replace the human sample.

### Leading-verb baseline

`bloom_verb_heuristic` maps the first verb of an English objective to a Bloom level from a fixed verb list in `03_build_dataset.py`. Of 14,158 English objectives: understand 7,108; apply 2,520; remember 2,371; analyze 656; evaluate 270; create 215; no leading verb from the list 1,018. It is a deliberately crude comparison point, since the same verb can signal different levels.

## Data dictionary

### `books.csv`
`slug`, `title`, `language` (en, es, pl), `discipline`, `subject`, `license`, `license_sources_disagree`, `license_url` (from the book metadata), `repo_license_file` (first line of the repository's LICENSE), `repo`, `source_commit`, `source_commit_date`, `source_url`, `n_modules`, `attribution`.

### `sections.jsonl.gz`
`book_slug`, `repo`, `module_id`, `section_title`, `module_class`, `unit_titles`, `chapter_number`, `chapter_title`, `position_in_chapter`, `n_objectives`, `language`. A section used by two books has two rows.

### `objectives.jsonl.gz`
`objective_id` (`repo:module:LOn`), `repo`, `module_id`, `objective_index`, `objective_text`, `objective_source` (abstract or section), `book_slugs`, `language`, `discipline`, `subject`, `license`, `lead_verb`, `leading_verbs`, `bloom_verb_heuristic`, `bloom_verb_heuristic_max`.

### `items.jsonl.gz`
Identity: `item_id` (`repo:module:exercise id`), `repo`, `module_id`, `exercise_xml_id`, `order_in_module`, `book_slugs`.
Context: `section_title`, `chapter_number`, `chapter_title`, `position_in_chapter`, `role`, `section_class`, `note_class`, `group_titles`, `language`, `discipline`, `subject`, `license`.
Text: `instruction_text`, `problem_text`, `solution_text`, `commentary_text`, `n_chars_problem`.
Flags: `format_rule`, `n_options`, `has_solution`, `has_math`, `has_image`, `has_table`, `text_in_source`, `embedded_exercise_refs`.
Links: `n_objectives_in_section`, `candidate_objective_ids`.
Duplicates: `problem_sha1`, `dup_group`, `dup_group_size`, `is_group_representative`, `in_core`.

### `annotation_queue.jsonl.gz`
One core exercise per row in the compact form the labelling step reads: `item_id`, `book`, `subject`, `chapter_title`, `section_title`, `role`, `group_titles`, `instruction`, `problem`, `solution` (first 1,500 characters), `objectives` (number, id, text).

### Label files (after the labelling step)
`runs/<run>/annotations.jsonl`: `item_id`, `unit` (items or objectives), `annotator` (model identifier or coder name), `effort`, `run`, then the fields of the relevant codebook.
