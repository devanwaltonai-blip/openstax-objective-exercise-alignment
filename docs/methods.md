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

- **Objectives** are read from wherever a book states them. The parser tries these places in order and takes the first that yields anything, recording it in `objective_source`: the section's abstract list (`abstract`); a section marked as learning objectives or outcomes (`section`); a note marked as learning objectives (`note`); a note marked as chapter objectives (`chapter_note`); a section titled "Learning objectives" with a list (`titled_section`); a "Questions to Consider" list (`questions_to_consider`); a numbered list of questions that opens the section (`leading_question`); a paragraph that begins "Learning Objectives:" (`inline_para`, the course-standard statements of *Life, Liberty, and the Pursuit of Happiness*); and, in *Principles of Accounting* only, the section title itself, which is that book's numbered objective (`section_title`). The stem ("By the end of this section, you will be able to") is dropped.
- **Scope and form of an objective.** `objective_scope` is `chapter` when the statement sits in a chapter opener or a chapter-objectives note, otherwise `section`. `objective_form` is `question` when the text ends in a question mark, and `topic` when a chapter opener's list is the chapter's section titles (at least half of its entries equal a section title of the same book); everything else is `statement`. Topic rows are kept and are never used as candidate objectives.
- **Exercises** are the `exercise` elements of the source: the problem, the solution where the book gives one, and any commentary. Mathematics is turned into linear text, images into `[image: alt text]`, lettered parts into `(a) … (b) …`.
- **Shared instructions.** Many exercises, mostly in mathematics, take their instruction from a line printed above a run of exercises ("For the following exercises, solve…"). The nearest such line is stored in `instruction_text`, with three rules. A line of six words or fewer with no closing punctuation is a heading and goes to `group_titles`. A line that says how many exercises it covers ("the next three exercises") is attached to that many and no more. `instruction_kind` is `directive` when the line tells the student what to do and `shared_context` when it gives data or a scenario; this is a keyword rule, tuned on English.
- **Key terms** are the glossary entries of each section: the term and the book's definition.
- **Section size.** Word, figure, table, example, equation, exercise and key-term counts per section.
- **Placement** (`role`) is read from the class of the enclosing section or note: worked example, in-text check, end-of-section practice, end-of-chapter practice, chapter review, other.
- **Format** (`format_rule`) is a rule-based first guess: multiple choice, true/false, fill in the blank, open response.

`03_build_dataset.py` adds the discipline and subject of each book, the licence of each row, chapter position, candidate objectives, duplicate groups, the core flags, translation links and a word-overlap baseline. It also gives every English objective a leading-verb code as a free baseline.

- **Candidate objectives.** `candidate_objective_ids` holds the objectives of the exercise's own section (`candidate_scope` = `section`). Where the section states none, it holds the objectives stated for the chapter (`chapter`). Where neither exists and the chapter's other sections state 40 objectives or fewer between them, it holds those (`chapter_sections`). Of the 68,401 core exercises, 64,442 have section candidates, 3,204 chapter candidates, 221 chapter-section candidates and 534 none.

- **Duplicates.** The same exercise often appears in several books (editions, bundles) or twice in one book. Exercises with the same normalised instruction and problem text share a `dup_group`; one per group is the representative.
- **Core set.** English, text present in the source, group representative: 68,401 exercises (`in_core`). 10,594 further English exercises are duplicates of these, and 18,518 rows across all languages are placeholders with no text. `core_set` applies the same rule within each language: 23,789 Spanish and 6,630 Polish exercises.
- **Translation links.** Nine Spanish and Polish books are translations of English books in the corpus and keep the exercise ids of the original. Where an id is unique in both the translation and the original, the translated row carries `translation_of_item_id` (25,432 rows: 19,508 Spanish, 5,924 Polish), and the English row lists its `translations`. As a check, 96% of linked pairs have the same number of answer options and 99.9% agree on whether a solution is given. Where a translated section's linked exercises point to one English section with the same number of objectives, the objectives are linked in order (`translation_of_objective_id`, 2,983 rows). The Polish books were adapted as well as translated, so a link means "derived from", not "identical in content".
- **Word-overlap baseline.** For every exercise with text and candidates, `lexical_scores` gives the TF-IDF cosine between the exercise (instruction plus problem) and each candidate objective, in the order of `candidate_objective_ids`, and `lexical_best_objective_id` names the highest. Words are lower-cased, English words lose common endings, and weights are computed within each language over all exercises and objectives. On the 79 pilot exercises that have two or more section candidates and a coded objective, the baseline chose the first objective coder A listed in 50 cases (63%); picking at random would be right 34% of the time, and coder B matched coder A in 74 (94%).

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
2. **Human validation.** `05_gold_sample.py` drew 600 core exercises and 300 objectives (redrawn from version 0.2, before any coding began), stratified by discipline with square-root allocation (so mathematics, 62% of the core set, takes 37% of the sample), one exercise per section. Two people code them independently from the same codebook, disagreements are settled by discussion, and the settled codes are the reference. The 120 pilot exercises are excluded because they shaped the codebook. Sampling weights are in the key files.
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

`bloom_verb_heuristic` maps the first verb of an English objective to a Bloom level from a fixed verb list in `03_build_dataset.py`. Of 16,183 English objectives: understand 7,826; apply 2,712; remember 2,518; analyze 695; evaluate 279; create 251; no leading verb from the list 1,902 (this group includes the 1,256 objectives written as questions). It is a deliberately crude comparison point, since the same verb can signal different levels.

## Data dictionary

### `books.csv`
`slug`, `title`, `language` (en, es, pl), `discipline`, `subject`, `license`, `license_sources_disagree`, `license_url` (from the book metadata), `repo_license_file` (first line of the repository's LICENSE), `repo`, `source_commit`, `source_commit_date`, `source_url`, `n_modules`, `attribution`.

### `sections.jsonl.gz`
`book_slug`, `repo`, `module_id`, `section_title`, `module_class`, `unit_titles`, `chapter_number`, `chapter_title`, `position_in_chapter`, `language`. Objectives: `n_objectives` (all rows from this section file), `n_section_objectives` (those usable as section candidates), `objective_source`, `objective_scope`. Size: `n_words`, `n_figures`, `n_tables`, `n_examples`, `n_equations`, `n_exercises`, `n_core_items`, `n_key_terms`. A section used by two books has two rows.

### `objectives.jsonl.gz`
`objective_id` (`repo:module:LOn`), `repo`, `module_id`, `chapter_number`, `objective_index`, `objective_text`, `objective_source` (one of the nine places listed under Collection), `objective_scope` (section, chapter), `objective_form` (statement, question, topic), `book_slugs`, `language`, `discipline`, `subject`, `license`, `lead_verb`, `leading_verbs`, `bloom_verb_heuristic`, `bloom_verb_heuristic_max`, `translation_of_objective_id`.

### `items.jsonl.gz`
Identity: `item_id` (`repo:module:exercise id`), `repo`, `module_id`, `exercise_xml_id`, `order_in_module`, `book_slugs`.
Context: `section_title`, `chapter_number`, `chapter_title`, `position_in_chapter`, `role`, `section_class`, `note_class`, `group_titles`, `language`, `discipline`, `subject`, `license`.
Text: `instruction_text`, `instruction_kind` (directive, shared_context), `problem_text`, `solution_text`, `commentary_text`, `n_chars_problem`.
Flags: `format_rule`, `n_options`, `has_solution`, `has_math`, `has_image`, `has_table`, `text_in_source`, `embedded_exercise_refs`.
Links: `n_objectives_in_section`, `candidate_objective_ids`, `candidate_scope` (section, chapter, chapter_sections).
Duplicates: `problem_sha1`, `dup_group`, `dup_group_size`, `is_group_representative`, `core_set` (en, es, pl or empty), `in_core` (true for the English core set).
Translations: `translation_of_item_id`, `translations` (language and item id of each translated copy).
Baseline: `lexical_scores`, `lexical_best_objective_id`.

### `key_terms.jsonl.gz`
`term_id` (`repo:module:Tn`), `repo`, `module_id`, `book_slugs`, `section_title`, `chapter_number`, `term`, `meaning`, `language`, `discipline`, `subject`, `license`.

### `annotation_queue.jsonl.gz`
One core exercise per row in the compact form the labelling step reads: `item_id`, `book`, `subject`, `chapter_title`, `section_title`, `role`, `group_titles`, `instruction`, `candidate_scope`, `problem`, `solution` (first 1,500 characters), `objectives` (number, id, text). When the candidates are chapter objectives, the request says so and the codebook tells the coder to treat them as the listed objectives.

### Label files (after the labelling step)
`runs/<run>/annotations.jsonl`: `item_id`, `unit` (items or objectives), `annotator` (model identifier or coder name), `effort`, `run`, then the fields of the relevant codebook.
