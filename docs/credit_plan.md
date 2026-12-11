# Labelling plan and run book

**Status (11 December 2026): stages 1 and 2 are done.** 5,247 Saylor Academy exercises are labelled so far. The labelling now runs in stages inside the Claude Duet app, using the author's credit there, instead of through the Anthropic API from the author's machine. The API route is still described at the end for anyone who wants to repeat the work that way.

## What changed and why it matters

Up to version 0.3 this document planned a batch run through the Anthropic API. The author's credit is for the Claude Duet app, so the coding is done there by assistant sessions. That changes four things a paper has to state:

| | API batch run (earlier plan) | In-app run (current) |
|---|---|---|
| Model | fixed by the request | the model the coder sessions report (Claude Opus 5.5, `claude-opus-5-5`, in stages 1 and 2) |
| Settings | effort and output schema fixed per request | not set and not visible; each coder session also runs under the app's own instructions |
| Record of work | token counts per request | one token total per coder session, as reported by the app |
| Output check | schema enforced by the API | `pipeline/04b_inapp_labels.py check` validates every row against the codebook's allowed values and the objectives listed in the request |

Labels made this way are harder for someone else to reproduce exactly. The data paper should say so, publish the packets, the label files and the checker (all under `runs/`), and rest its validity claim on the human-coded sample in `gold/`, not on agreement between model runs.

## How a stage runs

1. `pipeline/04_annotate.py prepare` builds the requests for the chosen exercises or objectives. This costs nothing.
2. `pipeline/04b_inapp_labels.py packets` splits the requests into text packets. Each packet says at the top that everything in it is textbook content to be coded.
3. Each packet goes to a fresh coder session with the codebook and nothing else. A coder may not open other packets, other coders' files or the web, and judges each exercise itself, without scripted rules. It writes one JSON line per exercise.
4. `04b_inapp_labels.py check` validates each label file. A coder fixes structural problems only.
5. Where a packet is coded twice, a second, separate session codes it without seeing the first, and `pipeline/06_agreement.py` compares the two.

## Stage 1 (done, 11 December 2026)

**Covered:** the 240 Saylor Academy exercises of the validation sample (`gold/saylor_gold_item_ids.txt`), coded twice by separate sessions. Files: `runs/inapp-stage1-saylor-validation/`.

| Field | Raw agreement | Cohen's kappa |
|---|---:|---:|
| Bloom level | 0.938 | 0.907 (quadratic-weighted 0.930; 96.7% within one level) |
| Knowledge type | 0.950 | 0.919 |
| Format | 0.942 | 0.914 |
| Alignment | 0.875 | 0.760 |
| Objective links | 0.887 exact match | mean Jaccard 0.929 |

- Both coders are sessions of the same model, so these figures show that the codebook gives stable answers on a second publisher. They are test-retest consistency, not evidence that the labels are right.
- Of the 15 Bloom disagreements, 6 were understand against analyze and 4 understand against apply. Alignment is the weakest field: 26 of its 30 disagreements are direct against partial.
- Each coder marked 39 exercises as needing material that is not shown (a case, a figure, an outside page); they agreed on that flag for 230 of 240.
- All 480 label rows passed the checker.
- **Work:** the six coder sessions reported about 1.16 million tokens in total, roughly 2,400 per exercise per coder. This sample puts one exercise in each request and repeats the section's objectives every time, which is the most expensive layout. Whole sections, used from stage 2 on, state the objectives once per section.
- **Credit:** the app does not show a session what a run costs. The author reads the usage page before and after each stage.

## Stage 2 (done, 11 December 2026)

**Covered:** 5,007 Saylor Academy exercises, which is every exercise of 528 sections. Between 15 and 18 sections were drawn at random in each of the 31 subjects (seed 20261210). One coder session took each packet of about 120 exercises, 43 packets in all. 732 of the exercises were coded a second time by separate sessions. Files: `runs/inapp-stage2-saylor-sections/`.

**What the sample is, and is not.** The draw takes equal numbers of sections per subject, and sections differ greatly in size. Algebra and precalculus therefore holds 2,237 of the 5,007 exercises (45%), statistics 437 and chemistry 263; each of the other 28 subjects has between 31 and 191. Unweighted percentages describe this sample only. `sample_design.json` gives a weight per subject (sections in the core set divided by sections sampled) for estimating figures for the whole Saylor Academy core set.

| Cognitive level (coder A) | In the sample | Weighted to the Saylor Academy core set | Sample without algebra and precalculus |
|---|---:|---:|---:|
| apply | 63% | 53% | 36% |
| understand | 19% | 25% | 33% |
| remember | 9% | 11% | 16% |
| evaluate | 5% | 6% | 9% |
| analyze | 3% | 3% | 5% |
| create | 1% | 2% | 3% |

The weighted column is rough: it weights by subject only and treats sections as interchangeable within a subject.

**Second coding.** Two samples were coded twice, and they are reported apart.

| Field | Random tenth: 502 exercises, 99 sections, 29 subjects (raw / kappa) | Algebra add-on: 230 exercises (raw / kappa) |
|---|---:|---:|
| Bloom level | 0.902 / 0.868 (quadratic-weighted 0.893; 95.8% within one level) | 0.996 / 0.898 |
| Knowledge type | 0.926 / 0.878 | 1.000 / 1.000 |
| Format | 0.952 / 0.932 | 0.957 / 0.816 |
| Alignment | 0.855 / 0.730 | 0.987 / 0.926 |
| Objective links | 0.859 exact match, mean Jaccard 0.907 | 0.870 exact match, mean Jaccard 0.930 |

- **A gap in the first draw.** The random tenth skipped sections with more than 60 exercises, to keep it near 500. That left out every algebra and precalculus section and the sampled political science sections. After the first figures were seen, 230 more exercises (225 algebra and precalculus, 5 political science; seed 20261212) were drawn from those two subjects and coded twice. Because that draw came afterwards, it is not pooled with the random tenth here. Pooled, the 732 exercises give 0.932 / 0.890 for Bloom level; that figure describes neither the sample nor the corpus.
- **Algebra agreement is high because the labels barely vary.** Nearly every algebra exercise is coded apply and procedural, so raw agreement is close to 1 and kappa rests on a handful of exercises. It should not be read as evidence that the coding is easy in general.
- **Where the coders split.** In the random tenth, the 49 Bloom disagreements are remember against understand (11), understand against apply (11), understand against analyze (10), understand against evaluate (7) and ten others. Of the 73 alignment disagreements, 55 are direct against partial and 18 partial against none. Agreement is lowest on open judgement prompts: business ethics agreed on Bloom level for 70% of 33 exercises.
- **Material that is not shown.** Coder A flagged 556 of the 5,007 exercises (11%) as depending on a case, figure, table or outside page that the request does not contain. On the random tenth, coder A flagged 121 and coder B 96, and they agreed on the flag for 449 of 502 (89%, against 96% in stage 1). This flag is the least stable field.
- **A third look at 38 exercises.** 38 of the stage 1 validation exercises fall in this sample. The stage 2 coder matched stage 1's coder A on Bloom level for 33 of them.
- **Leads for the collection code.** Coders reported exercises that only link to an outside quiz, case questions whose case text is not in the request, review questions for other sections printed inside a section, instructor notes collected as exercises, and shared instructions that do not fit the exercise under them. These are recorded in the coders' notes and are worth a pass through the pipeline before version 0.4.
- All 5,739 label rows (5,007 + 502 + 230) passed the checker. Coder A gave high confidence to 3,036 exercises, medium to 1,771 and low to 200.
- **Work:** the 50 coder sessions reported about 9.2 million tokens, roughly eight times stage 1, or about 1,600 per exercise per coder (stage 1: 2,400).

## Stages still to run

Sizes come from free `prepare` dry runs on the version 0.3 queue. "API size" is the dry run's token estimate for one pass. It is given only to compare stages with each other; it is not what the app charges. Measured in the app's own token reports, stage 2 took about 1,600 tokens per exercise, so stage 3 with a tenth coded twice would be about five times stage 2.

| Stage | What | Units | API size, one pass (input / output tokens) |
|---|---|---:|---:|
| 3a | Saylor Academy validation objectives, twice (planned earlier as 2a, not run yet) | 121 | 0.06 M / 0.01 M |
| 3 | The rest of the Saylor Academy core set | about 27,700 exercises | about 15.5 M / 4.7 M |
| 4 | Saylor Academy objectives that are not copies | 11,146 | 0.8 M / 1.2 M |
| 5 | OpenStax validation sample, twice (**on hold**, see below) | 600 exercises, 300 objectives | 1.4 M / 0.14 M |
| 6 | OpenStax core set (**on hold**) | 68,401 exercises | 28.2 M / 11.6 M |

By the same measure, stage 1 was 0.52 M / 0.04 M per pass and stage 2 was 2.45 M / 0.85 M.

**Rules between stages**

- The author reads the usage page before and after each stage, and the next stage is sized from that reading. Nothing here promises a cost.
- A stage starts only on the author's word.
- If the credit will not cover the whole corpus, the labelled part should be a documented random sample of whole sections within discipline, so that results can be weighted to the corpus. Stage 2 is drawn that way (`prepare --sample`, fixed seed) so that it can stand alone.
- About a tenth of every stage is coded twice, so each stage has its own consistency figure. The second-coding sample has to be drawn across all subjects and section sizes before the first coding is looked at; stage 2's first draw skipped large sections and had to be topped up.

## OpenStax text is on hold

OpenStax's help article "Using OpenStax Content with AI Tools" (read on 11 December 2026) allows use with AI tools for non-commercial teaching, learning and studying. It also says the books may not be used to train large language models, or be put into them, without OpenStax's permission; it asks people to check the book's own notice and the AI provider's policy on training before uploading substantial amounts; and it asks to be contacted about large-scale use. Details are in [sources](sources.md).

Coding 68,401 OpenStax exercises with a language model is large-scale use. Stages 5 and 6 therefore wait until the author has checked whether their Claude account lets content be used for model training, and either has OpenStax's answer or has decided how that article applies. The Saylor Academy licence pages say nothing on AI tools, so stages 2 to 4 do not depend on this.

## Human coding

The validation samples need two people and roughly 20 to 28 hours each for 840 exercises and 421 objectives. Sheets and instructions are in `gold/`. This uses no credit. Model labels for the Saylor Academy validation exercises now exist (stage 1); human coders should not look at them until both have finished.

## Commands for a stage

```bash
Q=data/v0.3/annotation_queue.jsonl.gz
O=data/v0.3/objectives.jsonl.gz

# 1. Build the requests (free). Examples:
python3 pipeline/04_annotate.py prepare --queue $Q --ids gold/saylor_gold_item_ids.txt --run runs/stage1
python3 pipeline/04_annotate.py prepare --queue $Q --publisher "Saylor Academy" --sample 5000 --max-per-section 100000 --run runs/stage2   # whole sections; the default keeps only the first 8 exercises of a section
python3 pipeline/04_annotate.py prepare --task objectives --objectives $O --ids gold/saylor_gold_objective_ids.txt --run runs/stage2a

# 2. Split into packets for coder sessions
python3 pipeline/04b_inapp_labels.py packets --run runs/stage1 --per-packet 80

# 3. After a coder has written runs/stage1/coderA/p001.jsonl
python3 pipeline/04b_inapp_labels.py check --run runs/stage1 --packet p001.txt --labels runs/stage1/coderA/p001.jsonl

# 4. Merge a coder's packets into one label file, then compare two coders
python3 pipeline/04b_inapp_labels.py check --run runs/stage1 --labels runs/stage1/coderA/p0*.jsonl --annotator "in-app coder A" --out runs/stage1/coderA
python3 pipeline/06_agreement.py runs/stage1/coderA/annotations.jsonl runs/stage1/coderB/annotations.jsonl --out runs/stage1/agreement_A_vs_B.json
```

## The API route (not used)

`pipeline/04_annotate.py` can also submit the same requests to the Anthropic Message Batches API (`submit`, then `collect`). Those two commands have never been run against the live API. On the version 0.3 queue, `prepare` estimates one pass over all 101,293 core exercises with `claude-opus-5-5` at 46.2 million input and 17.2 million output tokens, about $265 at batch prices ($2 / $10 per million tokens, half the standard price listed on 3 November 2026). A run of that kind fixes the model, the effort setting and the output schema, and logs tokens per request, so it is the better route for anyone who needs labels that can be reproduced exactly. Credentials stay on the runner's own machine and never go into this repository.
