# Design, methods and data dictionary

## Questions the dataset is built to answer

1. What cognitive demand do the practice exercises of open college textbooks make, by discipline and by where the exercise sits (worked example, in-text check, end-of-section, end-of-chapter)?
2. How often does an exercise ask for the level of thinking its section's objectives state, and in which direction do they miss?
3. Which objectives have no exercise that assesses them?
4. How reliably can language models apply an instructional-design codebook, measured against trained human coders?

## Unit of analysis

The main unit is one **exercise** as printed in a book section, linked to the **objectives** stated for that section. Objectives are a second unit with their own codes. Sections and books give the context.

## Collection

`01_fetch_sources.py` clones each source repository at its current commit and records the commit. Each publisher has its own reader, and both write the same tables: `02_parse_books.py` for the OpenStax book source (standard library only) and `02b_parse_saylor.py` for the Saylor Academy web pages (needs `lxml`). The rules below are for OpenStax; the Saylor Academy rules follow them.

- **Objectives** are read from wherever a book states them. The parser tries these places in order and takes the first that yields anything, recording it in `objective_source`: the section's abstract list (`abstract`); a section marked as learning objectives or outcomes (`section`); a note marked as learning objectives (`note`); a note marked as chapter objectives (`chapter_note`); a section titled "Learning objectives" with a list (`titled_section`); a "Questions to Consider" list (`questions_to_consider`); a numbered list of questions that opens the section (`leading_question`); a paragraph that begins "Learning Objectives:" (`inline_para`, the course-standard statements of *Life, Liberty, and the Pursuit of Happiness*); and, in *Principles of Accounting* only, the section title itself, which is that book's numbered objective (`section_title`). The stem ("By the end of this section, you will be able to") is dropped.
- **Scope and form of an objective.** `objective_scope` is `chapter` when the statement sits in a chapter opener or a chapter-objectives note, otherwise `section`. `objective_form` is `question` when the text ends in a question mark, and `topic` when a chapter opener's list is the chapter's section titles (at least half of its entries equal a section title of the same book); everything else is `statement`. Topic rows are kept and are never used as candidate objectives.
- **Exercises** are the `exercise` elements of the source: the problem, the solution where the book gives one, and any commentary. Mathematics is turned into linear text, images into `[image: alt text]`, lettered parts into `(a) … (b) …`.
- **Shared instructions.** Many exercises, mostly in mathematics, take their instruction from a line printed above a run of exercises ("For the following exercises, solve…"). The nearest such line is stored in `instruction_text`, with three rules. A line of six words or fewer with no closing punctuation is a heading and goes to `group_titles`. A line that says how many exercises it covers ("the next three exercises") is attached to that many and no more. `instruction_kind` is `directive` when the line tells the student what to do and `shared_context` when it gives data or a scenario; this is a keyword rule, tuned on English.
- **Key terms** are the glossary entries of each section: the term and the book's definition.
- **Section size.** Word, figure, table, example, equation, exercise and key-term counts per section.
- **Placement** (`role`) is read from the class of the enclosing section or note: worked example, in-text check, end-of-section practice, end-of-chapter practice, chapter review, other.
- **Format** (`format_rule`) is a rule-based first guess: multiple choice, true/false, fill in the blank, open response.

**Saylor Academy pages** (`02b_parse_saylor.py`). The archive's markup is uniform, so one set of rules covers all 82 books.

- **Sections** are the pages listed in a book's contents page, in order. A chapter's opening page is its introduction; pages outside the numbered chapters are front or back matter.
- **Objectives** are the entries of the page's "Learning Objectives" block (`objective_source` = `learning_objectives_block`). When the block opens with its own sentence instead of the usual stem, that sentence is kept in `objective_lead_in` and the entries are kept as printed. A block titled "Topics" on a chapter's opening page gives `topics_block` rows with `objective_form` = `topic`; they are never used as candidates. Objectives on a chapter's opening page have `objective_scope` = `chapter`.
- **Exercises** come from three kinds of block: exercise blocks ("Exercises", "Key Takeaways and Exercises", "Try It!", numbered examples), question-and-answer sets with a matching answer set (mathematics and chemistry), and a short list of boxed features whose titles mark them as exercises. A numbered list inside a block becomes one exercise per entry, with the sentence above the list as its `instruction_text`; a block with no list is one exercise. Worked examples keep their printed solution; a follow-up "test yourself" exercise after an example becomes its own in-text check.
- **Placement** (`role`) is read from titles: a page or block titled as end-of-chapter material, a chapter review, a sample exam or a comprehensive exercise is `end_of_chapter_practice` or `chapter_review`; examples are `worked_example`; "Try It!" and similar are `in_text_check`; other blocks on a section page are `end_of_section_practice`.
- **Format** uses the same rule-based guess, with one extra check: a lettered list is read as answer options only if most entries are not themselves questions.
- **Key terms** are the margin terms with their definitions.
- **Ids.** `module_id` is the page's chapter and section number (`s04-02`). Exercise ids are the page's own element ids with the book-specific leading token removed (see [sources](sources.md)); where nothing stable remained, a ten-character hash of the original id is used. All 52,403 ids are unique.
- The reader ran over all 82 books with no parse errors and no missing pages. 191 answer blocks could not be matched to a question set and were dropped. Nine further books were read and left out because they hold neither objectives nor exercises.

`03_build_dataset.py` merges the two publishers and adds the discipline and subject of each book, the licence of each row, chapter position, candidate objectives, duplicate groups, the core flags, translation links and a word-overlap baseline. It also gives every English objective a leading-verb code as a free baseline.

- **Candidate objectives.** `candidate_objective_ids` holds the objectives of the exercise's own section (`candidate_scope` = `section`). Where the section states none, it holds the objectives stated for the chapter (`chapter`). Where neither exists and the chapter's other sections state 40 objectives or fewer between them, it holds those (`chapter_sections`). Of the 101,293 core exercises, 88,873 have section candidates, 5,039 chapter candidates, 6,842 chapter-section candidates and 539 none. (OpenStax: 64,442, 3,204, 221 and 534. Saylor Academy: 24,431, 1,835, 6,621 and 5; its end-of-chapter pages state no objectives of their own.)

- **Duplicates.** The same exercise often appears in several books (editions, bundles) or twice in one book. Exercises with the same normalised instruction and problem text share a `dup_group`; one per group is the representative. Where a group spans both publishers (28 Saylor Academy exercises repeat an OpenStax one), the OpenStax row is the representative, so the OpenStax core set is the same as in version 0.2.
- **Copies of objectives.** An objective with the same wording, under the same section title, as an earlier objective carries `duplicate_of_objective_id`. These arise from editions of one book. 8,268 English objectives are marked (497 OpenStax, 7,771 Saylor Academy), leaving 26,832 to label.
- **Core set.** English, text present in the source, group representative: 101,293 exercises (`in_core`): 68,401 OpenStax and 32,892 Saylor Academy. 30,105 further English exercises are duplicates of these (10,594 OpenStax, 19,511 Saylor Academy), and 18,518 OpenStax rows across all languages are placeholders with no text. `core_set` applies the same rule within each language: 23,789 Spanish and 6,630 Polish exercises.
- **Translation links.** Nine Spanish and Polish books are translations of English books in the corpus and keep the exercise ids of the original. Where an id is unique in both the translation and the original, the translated row carries `translation_of_item_id` (25,432 rows: 19,508 Spanish, 5,924 Polish), and the English row lists its `translations`. As a check, 96% of linked pairs have the same number of answer options and 99.9% agree on whether a solution is given. Where a translated section's linked exercises point to one English section with the same number of objectives, the objectives are linked in order (`translation_of_objective_id`, 2,983 rows). The Polish books were adapted as well as translated, so a link means "derived from", not "identical in content".
- **Word-overlap baseline.** For every exercise with text and candidates, `lexical_scores` gives the TF-IDF cosine between the exercise (instruction plus problem) and each candidate objective, in the order of `candidate_objective_ids`, and `lexical_best_objective_id` names the highest. Words are lower-cased, English words lose common endings, and weights are computed within each publisher and language over all its exercises and objectives, so adding a publisher does not move existing scores. On the 79 pilot exercises that have two or more section candidates and a coded objective, the baseline chose the first objective coder A listed in 50 cases (63%); picking at random would be right 34% of the time, and coder B matched coder A in 74 (94%). The pilot exercises are all OpenStax; the baseline has not been checked on Saylor Academy exercises.

The OpenStax reader ran over all 53 repositories with no parse errors.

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

1. **Model labelling.** `04_annotate.py prepare` builds one request per section (its objectives, with any lead-in sentence, and up to eight of its exercises). Since 11 December 2026 the coding is done in stages by assistant sessions inside the Claude Duet app, not through the API: `04b_inapp_labels.py` puts the requests into text packets, each packet goes to a fresh coder session with the codebook, and the same script validates every returned row. About a tenth of each stage is coded a second time by a separate session for a consistency figure. Compared with an API batch run, the model's settings are not fixed or visible, each session also runs under the app's own instructions, and only a token total per session is recorded, so exact reproduction is harder; the packets, label files and checker are published for that reason. How much of the corpus gets labelled depends on the author's credit; if it is a part, it will be a documented random sample of whole sections within discipline. OpenStax text is on hold until the publisher's guidance on AI tools is settled. See the [run book](credit_plan.md).
2. **Human validation.** `05_gold_sample.py` drew 600 core exercises and 300 objectives from the OpenStax books (version 0.2), stratified by discipline with square-root allocation (so mathematics, 62% of that core set, takes 37% of the sample), one exercise per section. For version 0.3 a supplementary sample of 240 exercises and 121 objectives was drawn from the Saylor Academy books with the same design, leaving the first sample untouched. Two people code them independently from the same codebook, disagreements are settled by discussion, and the settled codes are the reference. The 120 pilot exercises are excluded because they shaped the codebook. Sampling weights are in the key files.
3. **Reporting.** `06_agreement.py` gives raw agreement and Cohen's kappa per field, quadratic-weighted kappa for the ordered Bloom scale, and set overlap for the objective links. The paper should report human–human, model–human and model–model agreement, by discipline and by publisher.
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

### Stage 1 of the in-app labelling (11 December 2026)

Two separate sessions of one model (Claude Opus 5.5, as the sessions reported) each coded the 240 Saylor Academy validation exercises with the current codebook. Files: `runs/inapp-stage1-saylor-validation/`.

| Field | Raw agreement | Cohen's kappa |
|---|---:|---:|
| Bloom level | 0.938 | 0.907 (quadratic-weighted 0.930; 96.7% within one level) |
| Knowledge type | 0.950 | 0.919 |
| Format | 0.942 | 0.914 |
| Alignment | 0.875 | 0.760 |
| Objective links | 0.887 exact match | mean Jaccard 0.929 |

Of the 15 Bloom disagreements, 6 were understand against analyze and 4 understand against apply; 26 of the 30 alignment disagreements were direct against partial. Each coder flagged 39 exercises as depending on material that is not shown. This is test-retest consistency of one model on a second publisher. It says nothing yet about validity, which waits for the human coding of the same 240 exercises.

### Stage 2 of the in-app labelling (11 December 2026)

One coder session per packet labelled 5,007 Saylor Academy exercises: every exercise of 528 sections, with 15 to 18 sections drawn at random in each of the 31 subjects (seed 20261210). Sections differ greatly in size, so algebra and precalculus supplies 45% of the exercises; `sample_design.json` in the run folder gives per-subject weights. Files: `runs/inapp-stage2-saylor-sections/`.

Separate sessions coded two subsamples a second time. The first is a random tenth of the sampled sections (502 exercises, 99 sections, 29 subjects; seed 20261211). Its rule skipped sections with more than 60 exercises, which excluded all algebra and precalculus sections and the sampled political science sections. The second (230 exercises from those two subjects; seed 20261212) was drawn after the first figures were seen, to cover that gap, and is reported apart.

| Field | Random tenth, n = 502 (raw / kappa) | Algebra add-on, n = 230 (raw / kappa) |
|---|---:|---:|
| Bloom level | 0.902 / 0.868 (quadratic-weighted 0.893; 95.8% within one level) | 0.996 / 0.898 |
| Knowledge type | 0.926 / 0.878 | 1.000 / 1.000 |
| Format | 0.952 / 0.932 | 0.957 / 0.816 |
| Alignment | 0.855 / 0.730 | 0.987 / 0.926 |
| Objective links | 0.859 exact match, mean Jaccard 0.907 | 0.870 exact match, mean Jaccard 0.930 |

In the random tenth, 40 of the 49 Bloom disagreements have understand on one side, and 55 of the 73 alignment disagreements are direct against partial. Algebra agreement is near 1 because almost every algebra exercise is coded apply and procedural; its kappa rests on very few exercises. Coder A flagged 11% of the stage's exercises as depending on material the request does not show, and the two coders agreed on that flag for 89% of the random tenth, the weakest result of any field. As in stage 1, both coders are sessions of one model: this is consistency, not validity. More detail is in the [run book](credit_plan.md).

### Leading-verb baseline

`bloom_verb_heuristic` maps the first verb of an English objective to a Bloom level from a fixed verb list in `03_build_dataset.py`. Of 35,100 English objectives: understand 16,577; remember 6,472; apply 3,640; analyze 1,341; create 363; evaluate 348; no leading verb from the list 6,359 (this group includes the 2,720 objectives written as questions, and noun-phrase objectives that follow a lead-in sentence). The lead-in is not used. It is a deliberately crude comparison point, since the same verb can signal different levels.

## Data dictionary

### `books.csv`
`slug` (Saylor Academy books begin `saylor-`), `title`, `publisher`, `language` (en, es, pl), `discipline`, `subject`, `license`, `license_sources_disagree`, `license_url` (from the book metadata), `repo_license_file` (first line of the repository's LICENSE; OpenStax only), `repo`, `source_commit`, `source_commit_date`, `source_url`, `n_modules`, `attribution`.

### `sections.jsonl.gz`
`publisher`, `book_slug`, `repo`, `module_id`, `section_title`, `module_class`, `unit_titles`, `chapter_number`, `chapter_title`, `position_in_chapter`, `language`. Objectives: `n_objectives` (all rows from this section file), `n_section_objectives` (those usable as section candidates), `objective_source`, `objective_scope`. Size: `n_words`, `n_figures`, `n_tables`, `n_examples`, `n_equations`, `n_exercises`, `n_core_items`, `n_key_terms`. A section used by two books has two rows.

### `objectives.jsonl.gz`
`objective_id` (`repo:module:LOn`), `publisher`, `repo`, `module_id`, `chapter_number`, `objective_index`, `objective_text`, `objective_lead_in` (the sentence printed above the objective when it is not the usual stem, else empty), `objective_source` (one of the places listed under Collection), `objective_scope` (section, chapter), `objective_form` (statement, question, topic), `book_slugs`, `language`, `discipline`, `subject`, `license`, `lead_verb`, `leading_verbs`, `bloom_verb_heuristic`, `bloom_verb_heuristic_max`, `translation_of_objective_id`, `duplicate_of_objective_id`.

### `items.jsonl.gz`
Identity: `item_id` (`repo:module:exercise id`), `publisher`, `repo`, `module_id`, `exercise_xml_id`, `order_in_module`, `book_slugs`.
Context: `section_title`, `chapter_number`, `chapter_title`, `position_in_chapter`, `role`, `section_class`, `note_class`, `group_titles`, `language`, `discipline`, `subject`, `license`.
Text: `instruction_text`, `instruction_kind` (directive, shared_context), `problem_text`, `solution_text`, `commentary_text`, `n_chars_problem`.
Flags: `format_rule`, `n_options`, `has_solution`, `has_math`, `has_image`, `has_table`, `text_in_source`, `embedded_exercise_refs`.
Links: `n_objectives_in_section`, `candidate_objective_ids`, `candidate_scope` (section, chapter, chapter_sections).
Duplicates: `problem_sha1`, `dup_group`, `dup_group_size`, `is_group_representative`, `core_set` (en, es, pl or empty), `in_core` (true for the English core set).
Translations: `translation_of_item_id`, `translations` (language and item id of each translated copy).
Baseline: `lexical_scores`, `lexical_best_objective_id`.

### `key_terms.jsonl.gz`
`term_id` (`repo:module:Tn`), `publisher`, `repo`, `module_id`, `book_slugs`, `section_title`, `chapter_number`, `term`, `meaning`, `language`, `discipline`, `subject`, `license`.

### `annotation_queue.jsonl.gz`
One core exercise per row in the compact form the labelling step reads: `item_id`, `publisher`, `book`, `subject`, `chapter_title`, `section_title`, `role`, `group_titles`, `instruction`, `candidate_scope`, `problem`, `solution` (first 1,500 characters), `objectives` (number, id, text), `objectives_lead_in`. When the candidates are chapter objectives, the request says so and the codebook tells the coder to treat them as the listed objectives.

### Label files (after the labelling step)
`runs/<run>/annotations.jsonl`: `item_id`, `unit` (items or objectives), `annotator` (model identifier or coder name), `effort` (API runs only), `run`, then the fields of the relevant codebook.
