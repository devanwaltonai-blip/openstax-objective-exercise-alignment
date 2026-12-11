# Labelling plan and run book

**Status (11 December 2026): stage 1 is done.** The labelling now runs in stages inside the Claude Duet app, using the author's credit there, instead of through the Anthropic API from the author's machine. The API route is still described at the end for anyone who wants to repeat the work that way.

## What changed and why it matters

Up to version 0.3 this document planned a batch run through the Anthropic API. The author's credit is for the Claude Duet app, so the coding is done there by assistant sessions. That changes four things a paper has to state:

| | API batch run (earlier plan) | In-app run (current) |
|---|---|---|
| Model | fixed by the request | the model the coder sessions report (Claude Opus 5.5, `claude-opus-5-5`, in stage 1) |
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

## Stages still to run

Sizes come from free `prepare` dry runs on the version 0.3 queue. "API size" is the dry run's token estimate for one pass. It is given only to compare stages with each other; it is not what the app charges.

| Stage | What | Units | API size, one pass (input / output tokens) |
|---|---|---:|---:|
| 2a | Saylor Academy validation objectives, twice | 121 | 0.06 M / 0.01 M |
| 2b | A first block of whole Saylor Academy sections, spread across disciplines; one section in ten coded twice | about 5,000 exercises | 3.1 M / 0.9 M |
| 3 | The rest of the Saylor Academy core set | about 27,900 exercises | about 14.9 M / 4.7 M |
| 4 | Saylor Academy objectives that are not copies | 11,146 | 0.8 M / 1.2 M |
| 5 | OpenStax validation sample, twice (**on hold**, see below) | 600 exercises, 300 objectives | 1.4 M / 0.14 M |
| 6 | OpenStax core set (**on hold**) | 68,401 exercises | 28.2 M / 11.6 M |

By the same measure, stage 1 was 0.52 M / 0.04 M per pass.

**Rules between stages**

- The author reads the usage page before and after each stage, and the next stage is sized from that reading. Nothing here promises a cost.
- A stage starts only on the author's word.
- If the credit will not cover the whole corpus, the labelled part should be a documented random sample of whole sections within discipline, so that results can be weighted to the corpus. Stage 2b is drawn that way (`prepare --sample`, fixed seed) so that it can stand alone.
- One section in ten is coded twice in every stage, so each stage has its own consistency figure.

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
python3 pipeline/04_annotate.py prepare --queue $Q --publisher "Saylor Academy" --sample 5000 --run runs/stage2b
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
