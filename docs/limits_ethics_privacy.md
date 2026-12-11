# Known limits, ethics and privacy

## Known limits

- **Labels are not in this version.** Version 0.2 has text, structure, a rule-based format guess, a leading-verb baseline for objectives and a word-overlap baseline for the exercise-to-objective link. The cognitive-level and alignment labels are designed and piloted only.
- **One publisher.** All books are from OpenStax. Findings describe these books, not college textbooks in general.
- **Mathematics dominates.** 62% of core exercises are mathematics, and developmental mathematics alone is 32%. Report results by discipline, or weight them; pooled figures mostly describe mathematics drills.
- **Health, computing and engineering are thin.** Many newer books (nursing, computer science, most business titles) keep their exercises in OpenStax's separate exercise bank, so their exercises appear here only as placeholders. 18,518 exercise rows have no text. The objectives of those books are present.
- **Objectives are linked at section or chapter level.** The source does not say which objective an exercise was written for. `candidate_objective_ids` lists all objectives of the section, or of the chapter where the section states none; the exercise-to-objective link is a label to be coded, with its own error. Alignment against chapter objectives (3,425 core exercises, mostly statistics) is a looser test than alignment against section objectives, so report the two apart using `candidate_scope`.
- **Books state objectives in different forms.** Most are behaviour statements. 1,256 are questions ("Why do nations trade?", in the business and college-success books), 326 in *Life, Liberty, and the Pursuit of Happiness* are course-standard statements shared by many sections, and 135 in *Principles of Accounting* are section titles phrased as objectives. `objective_source` and `objective_form` let an analysis include or drop each kind.
- **Some books state no objectives.** *Organic Chemistry* states none; it has no core exercises either, since its exercises are placeholders. 534 core exercises, in *Introductory Statistics* and *Principles of Economics*, sit in chapters with no stated objectives and can be coded for cognitive level but not for alignment.
- **Objective recovery is rule-based.** The rules were written from the markup of these 53 repositories and spot-checked by reading samples from each rule, not audited row by row. A book that states objectives in a tenth way would be missed.
- **Shared instructions can still be wrong.** The instruction or scenario printed above a run of exercises is attached to every exercise in the run, unless it says how many it covers. Scenarios that silently apply to only the next exercise are still attached to the whole run. `instruction_kind` is a keyword guess. The codebook tells coders to ignore an instruction that plainly does not fit.
- **The word-overlap baseline is a floor, not a label.** It rewards shared vocabulary and knows nothing about the behaviour an objective names. It was checked on 79 pilot exercises only.
- **Plain-text maths.** Formulas are flattened to linear text, which loses some layout (stacked fractions, matrices). Images are reduced to their alt text, which is missing or wrong for some figures; 3,593 core exercises have an image.
- **Duplicates are exact-text only.** Near-duplicates (the same drill with different numbers, or light edits between editions) remain separate items.
- **Errors in the source carry over.** At least one book solution was seen that answers a different question from the exercise it is attached to.
- **Spanish and Polish** books are collected (32,088 exercise rows; 23,789 and 6,630 unique with text) and linked to their English originals where they are translations, but are outside the labelling plan. Links rest on shared exercise ids; they were checked on structure (answer options, solutions) and by reading a sample, not one by one. The Polish books are adaptations, so linked exercises can differ in content.
- **The exercise bank is not included.** The 18,518 placeholder rows point to OpenStax's separate exercise bank. Its site could not be reached from the environment this corpus was built in, and its terms of use were not reviewed, so no attempt was made to collect it.
- **A snapshot.** Books change. The commits in `data/source_manifest.json` fix what this version describes.
- **Bloom's taxonomy is contested.** Levels are hard to assign from the text of a task alone, because the demand depends on what the student was taught. The codebook asks coders to assume a student who has just studied the section, and agreement is reported so readers can judge.

## Ethics

- **No human participants.** The dataset contains published textbook content only. No students, teachers or users were observed, surveyed or recorded, so there was nothing for an ethics board to review. Human coders of the validation sample are co-workers on the project, not research subjects.
- **Respect for the source.** Collection used the publisher's own public repositories through git, at a rate of one shallow clone at a time, and took only the folders needed. The publisher's reading site was not crawled.
- **Licence obligations.** Most text is CC BY-NC-SA 4.0. The dataset keeps that licence, credits OpenStax and each book, links to the source commit, and states that the text was changed (extracted, flattened, coded). Commercial reuse of the NC-licensed text is not permitted without OpenStax's permission.
- **Language-model processing.** The labelling step sends exercise and objective text to a commercial API. OpenStax's published guidance allows use with AI tools for non-commercial educational purposes under the book licence; part of that guidance could not be read in full during this project and should be checked before the step is run.
- **Possible misuse.** The exercises with solutions could be used to train systems that answer textbook homework. This content is already public and already in other datasets; the added labels do not make that easier.
- **Model-made labels.** Labels from language models will be published as such, with the model, the instructions and agreement figures, and never presented as expert judgement.

## Privacy

- No personal data was collected. Author and contributor names in the source metadata were left out.
- Exercises may name public figures or fictional people as part of a problem. These are textbook content.
- No accounts were used and no sign-in was needed to collect the data.
