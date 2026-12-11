# Changelog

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
