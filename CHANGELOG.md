# Changelog

## After version 0.3 (11 December 2026): first labels, no change to the data

- **Labelling moved into the Claude Duet app.** It runs in stages by assistant sessions instead of through the API. `pipeline/04b_inapp_labels.py` packs requests for coder sessions and validates what they return. The [run book](docs/credit_plan.md) is rewritten as a staged plan and says what this route makes harder to reproduce.
- **Stage 1 labels:** the 240 Saylor Academy validation exercises, coded twice by separate sessions of one model, in `runs/inapp-stage1-saylor-validation/`. Cohen's kappa between the two: 0.91 cognitive level, 0.92 knowledge type, 0.91 format, 0.76 alignment.
- **Stage 2 labels:** 5,007 Saylor Academy exercises (every exercise of 528 sections, 15 to 18 sections per subject in 31 subjects), in `runs/inapp-stage2-saylor-sections/`. 732 were coded twice. On the random tenth (502 exercises, no algebra): kappa 0.87 cognitive level, 0.88 knowledge type, 0.93 format, 0.73 alignment. On 230 added algebra and political science exercises: the coders agreed on cognitive level for all but one. The run book reports the sample's make-up, the weights and what the coders flagged.
- **OpenStax and AI tools.** OpenStax's help article on AI tools was read in full. Its condition on training language models is now in the licence file and in [sources](docs/sources.md), and labelling of OpenStax exercises is on hold.

## Version 0.3 (11 December 2026)

A second publisher. The OpenStax rows are the same as in version 0.2 apart from the new columns.

**New source: Saylor Academy's 2012 textbook archive**
- 91 public repositories were fetched and read; 82 books are in the data. Nine books state no objectives and print no exercises, and were left out (they are listed in the output of `02b_parse_saylor.py`).
- Added: 9,654 sections, 18,917 objectives, 52,403 exercises and 28,922 key terms. 32,892 exercises are new unique English exercises with text, which takes the core set from 68,401 to 101,293.
- The archive holds several editions and recombined volumes of some books (the business-law books above all), so 19,511 of its exercises are copies of another and stay outside the core set, as edition copies already did for OpenStax. 28 of those are the same question as an OpenStax exercise.
- All 82 books are under CC BY-NC-SA 3.0 and ask not to be attributed to their original creators. Element ids from the source are stored without their book-specific leading token for that reason. See [sources](docs/sources.md).
- The new books change the balance of the corpus: business went from 3,324 to 12,692 core exercises, social science from 2,864 to 7,020, and mathematics fell from 62% to 51% of the core set.

**New columns**
- `publisher` on every table.
- `objective_lead_in`: the sentence a book prints above its list of objectives when it is not the usual stem (3,910 objectives, all Saylor Academy), for example "After reading this chapter, you should understand the following:". The objective text is kept as printed; the lead-in says how to read it.
- `duplicate_of_objective_id`: an objective with the same wording under the same section title as an earlier one (other editions of a book). 8,268 English objectives are such copies, 497 of them in OpenStax books. The labelling step skips them.
- `objective_source` has two new values for the Saylor Academy books: `learning_objectives_block` and `topics_block`.
- `books.csv` records `publisher`; a Saylor Academy book's attribution line follows the wording its licence page asks for.

**Unchanged on purpose**
- The OpenStax core set, candidate objectives and word-overlap scores are identical to version 0.2. Word weights for the baseline are now computed per publisher so that adding books does not move existing scores. `dup_group_size` grew for 26 OpenStax exercises that a Saylor Academy exercise repeats.

**Validation sample**
- The 600 exercises and 300 objectives drawn for version 0.2 are kept as they are. A supplementary sample of 240 exercises and 121 objectives from the Saylor Academy books was drawn with the same design (`gold/saylor_*`).

**Labelling plan**
- Labelling every core exercise with two models would now cost about $574 by estimate, more than the $500 available. The [run book](docs/credit_plan.md) has a plan that fits: every exercise once with the main model, and a second model on a 30,000-exercise sample.

**Name**
- The corpus is now the *Open Textbook Objective–Exercise Alignment Corpus*.

## Version 0.2 (11 December 2026)

No new sources. The same 87 books at the same commits, read more completely.

**Objectives**
- Objectives are now found in the nine places the books state them, not two. Version 0.1 read only section abstracts and sections marked as learning objectives. Version 0.2 also reads objective notes, chapter-objective notes, sections titled "Learning objectives", opening lists of questions, "Questions to Consider" lists, the standards line of *Life, Liberty, and the Pursuit of Happiness*, and the section titles of *Principles of Accounting*, which are that book's numbered objectives. Objectives rose from 17,285 to 19,824 (English: 14,158 to 16,183). `objective_source` records the place.
- `objective_scope` says whether an objective is stated for a section or for a whole chapter (1,204 are chapter-level).
- `objective_form` marks 1,256 objectives written as questions and 411 rows that are chapter outlines (lists of section titles) and not objectives. Outlines are kept for transparency and never offered as candidates. Version 0.1 treated them as objectives.
- An exercise whose section states no objectives now gets the objectives stated for its chapter, with `candidate_scope` saying which kind it has. Core exercises with candidate objectives rose from 59,192 (86%) to 67,867 (99%). The 534 left are in chapters of *Introductory Statistics* and *Principles of Economics* that state none.

**Exercises**
- A short heading printed above a run of exercises ("General Problems") is now stored as a group title, not as the exercises' instruction.
- An instruction that says how many exercises it covers ("answer the next three exercises") is no longer attached to exercises after those.
- `instruction_kind` separates a directive ("Solve the following") from shared context (data or a scenario the exercises draw on). It is a keyword rule and less reliable outside English.
- Together these changed the instruction of 2,294 exercises. Because duplicates are found from instruction plus problem text, the core set moved from 68,457 to 68,401 (93 exercises left it, 37 joined).
- 7,000 exercises changed `role`, because their sections are now recognised as stating objectives: 4,190 in *Principles of Accounting* and high-school *Physics* moved from end-of-chapter to end-of-section practice, 1,651 in *Life, Liberty, and the Pursuit of Happiness* from other to in-text check, and the rest are in the Polish economics books and *Contemporary Mathematics*.

**New**
- `core_set` gives a unique-with-text set for Spanish (23,789) and Polish (6,630) as well as English. `in_core` still means the English set.
- `translation_of_item_id` links 25,432 Spanish and Polish exercises to the English exercise they were translated from, and `translations` lists the reverse. `translation_of_objective_id` links 2,983 objectives.
- `lexical_scores` and `lexical_best_objective_id`: a word-overlap baseline for which candidate objective an exercise matches.
- `key_terms.jsonl.gz`: 32,074 glossary terms with definitions.
- Sections carry word, figure, table, example, equation, exercise and key-term counts.

**Validation sample**
- Redrawn from version 0.2 with the same design and seed, because no human coding had started: 600 exercises and 300 objectives. The version 0.1 id lists should not be used.

**Labelling plan**
- Re-estimated on the new queue: $350 planned of $500 (was $344), because there are about 2,000 more English objectives to code.

## Version 0.1 (11 December 2026)

First collection: 87 books, 10,184 sections, 17,285 objectives, 129,600 exercise rows, core set of 68,457.
