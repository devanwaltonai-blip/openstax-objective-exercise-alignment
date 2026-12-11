# Known limits, ethics and privacy

## Known limits

- **Labels are not in this version.** Version 0.1 has text, structure, a rule-based format guess and a leading-verb baseline for objectives. The cognitive-level and alignment labels are designed and piloted only.
- **One publisher.** All books are from OpenStax. Findings describe these books, not college textbooks in general.
- **Mathematics dominates.** 62% of core exercises are mathematics, and developmental mathematics alone is 32%. Report results by discipline, or weight them; pooled figures mostly describe mathematics drills.
- **Health, computing and engineering are thin.** Many newer books (nursing, computer science, most business titles) keep their exercises in OpenStax's separate exercise bank, so their exercises appear here only as placeholders. 18,518 exercise rows have no text. The objectives of those books are present.
- **Objectives are linked at section level.** The source does not say which objective an exercise was written for. `candidate_objective_ids` lists all objectives of the section; the exercise-to-objective link is a label to be coded, with its own error.
- **Some sections state no objectives**, most often end-of-chapter exercise sections. 9,265 core exercises have no candidate objectives and can be coded for cognitive level but not for alignment.
- **Shared instructions can be stale.** The instruction or scenario printed above a run of exercises is attached to every exercise in the run. In a rough check, about 3% of attached instructions did not look like instructions, and some of those belong to an earlier exercise. The codebook tells coders to ignore one that plainly does not fit.
- **Plain-text maths.** Formulas are flattened to linear text, which loses some layout (stacked fractions, matrices). Images are reduced to their alt text, which is missing or wrong for some figures; 3,594 core exercises have an image.
- **Duplicates are exact-text only.** Near-duplicates (the same drill with different numbers, or light edits between editions) remain separate items.
- **Errors in the source carry over.** At least one book solution was seen that answers a different question from the exercise it is attached to.
- **Spanish and Polish** books are collected (32,088 exercise rows) but are outside the core set and the labelling plan.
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
