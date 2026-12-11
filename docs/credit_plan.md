# Labelling budget and run book

**Status: nothing has been spent.** The labelling step is the only part of the project that costs money, and it runs from your own machine with your own credentials.

## Before you start

- **Provider.** The credits are with Anthropic (confirmed 10 December 2026), which is what `pipeline/04_annotate.py` is written for.
- **Prices.** Standard prices per million tokens used here (input / output): `claude-opus-5-5` $4 / $20, `claude-sonnet-5-5` $2 / $10, `claude-haiku-5-5` $0.10 / $0.50, as listed on 3 November 2026. The Message Batches API bills at half of these. Check the current price page before a large run.
- **Token counts are estimates.** Input is estimated from character counts. Output is assumed at 170 tokens per exercise and 110 per objective, including the model's reasoning at low effort. The paid pilot in step 0 replaces these guesses with measured usage. If output runs at twice the assumption, the main pass costs about $437 instead of $265, which is why the decision rule below matters.
- **Publishers' guidance on AI tools.** Read the full OpenStax FAQ entry mentioned in [sources](sources.md) before sending book text to an API. The Saylor Academy licence pages say nothing on AI tools.

## Plan for $500

Version 0.3 has 101,293 core exercises, up from 68,401. Labelling all of them with two models, as the earlier plan did, is estimated at about $574 with the other steps included, which is over budget. This plan keeps one full pass with the main model and moves the second model to a sample.

| Step | What | Model | Estimate |
|---|---|---|---:|
| 0 | Paid pilot on about 400 exercises: measures real token use and checks the output | Opus 5.5 | $1 |
| 1 | Model labels for the human validation samples (840 exercises, 421 objectives) | Opus 5.5 | $6 |
| 2 | Main pass: all 101,293 core exercises ($173 OpenStax, $92 Saylor Academy) | Opus 5.5 | $265 |
| 3 | Second independent pass on a 30,000-exercise sample spread across subjects, for model-to-model agreement | Sonnet 5.5 | $42 |
| 4 | Third, low-cost pass over everything, to show how a small model compares | Haiku 5.5 | $7 |
| 5 | Objectives: the 26,832 English objectives that are not copies, two models | Opus 5.5 and Sonnet 5.5 | $50 |
| 6 | Test-retest: repeat 5,000 exercises with the main model | Opus 5.5 | $13 |
| 7 | Re-code sampled exercises where the two models differ, at higher effort | Opus 5.5 | $20 |
| | **Planned** | | **$404** |
| | Reserve for higher token use, retries and prompt changes | | $96 |

All figures use batch pricing and were estimated on the version 0.3 queue with `prepare`, which costs nothing. Step 7 is a guess that depends on how often the models differ.

**Decision rule after step 0.** Rescale the estimates with the measured token use before submitting step 2.

- If the main pass would cost up to about $300, follow the plan.
- If it would cost more, make Sonnet 5.5 the model for the full pass (estimated at $132, half the Opus cost) and run Opus 5.5 on the 30,000-exercise sample instead (about $84). Every exercise still gets a label, and the sample still gives agreement between two models.
- Another way to stay inside the budget is to label one publisher only: `--publisher "OpenStax"` or `--publisher "Saylor Academy"` restricts any run.

Spanish and Polish exercises are not in the plan: the links to their English originals let English labels be carried over at no cost.

## What you need

- Python 3.10 or later and `pip install anthropic`.
- Credentials on your own machine: run `ant auth login` once (browser sign-in to the Claude Console), or set `ANTHROPIC_API_KEY` in your shell. Do not put a key in any file in this repository and do not paste it into a chat. If Claude Code warns that its own `/login` is expiring, run `/login` before `ant auth login`.
- About a day of elapsed time: batches usually finish within hours, and are allowed up to 24.

## Commands

Each run has three stages. `prepare` costs nothing and prints an estimate. `submit` refuses to send anything if the estimate is above the `--max-usd` you give. `collect` waits, downloads, validates and reports actual token use.

```bash
Q=data/v0.3/annotation_queue.jsonl.gz
O=data/v0.3/objectives.jsonl.gz

# Step 0: paid pilot
python3 pipeline/04_annotate.py prepare --queue $Q --run runs/pilot-opus --sample 400
python3 pipeline/04_annotate.py submit  --run runs/pilot-opus --max-usd 5
python3 pipeline/04_annotate.py collect --run runs/pilot-opus        # read usage.json, then rescale the estimates

# Step 1: model labels for the validation samples (then submit and collect each)
python3 pipeline/04_annotate.py prepare --queue $Q --ids gold/gold_item_ids.txt --run runs/gold-items-opus
python3 pipeline/04_annotate.py prepare --queue $Q --ids gold/saylor_gold_item_ids.txt --run runs/gold-items-saylor-opus
python3 pipeline/04_annotate.py prepare --task objectives --objectives $O --ids gold/gold_objective_ids.txt --run runs/gold-objectives-opus
python3 pipeline/04_annotate.py prepare --task objectives --objectives $O --ids gold/saylor_gold_objective_ids.txt --run runs/gold-objectives-saylor-opus

# Step 2: main pass
python3 pipeline/04_annotate.py prepare --queue $Q --run runs/full-opus
python3 pipeline/04_annotate.py submit  --run runs/full-opus --max-usd 300
python3 pipeline/04_annotate.py collect --run runs/full-opus

# Step 3: second model on a 30,000-exercise sample
python3 pipeline/04_annotate.py prepare --queue $Q --run runs/sample-sonnet --model claude-sonnet-5-5 --sample 30000
# Step 4: small model, everything
python3 pipeline/04_annotate.py prepare --queue $Q --run runs/full-haiku --model claude-haiku-5-5
# Step 5: objectives (copies in other editions are skipped automatically)
python3 pipeline/04_annotate.py prepare --task objectives --objectives $O --run runs/objectives-opus
python3 pipeline/04_annotate.py prepare --task objectives --objectives $O --run runs/objectives-sonnet --model claude-sonnet-5-5

# One publisher only, for any of the above
python3 pipeline/04_annotate.py prepare --queue $Q --run runs/saylor-opus --publisher "Saylor Academy"

# Agreement between any two label files (exercises present in both are compared)
python3 pipeline/06_agreement.py runs/full-opus/annotations.jsonl runs/sample-sonnet/annotations.jsonl --out runs/agreement_opus_sonnet.json
```

## What has and has not been tested

- `prepare` has been run on the whole version 0.3 queue, on each publisher, on the 30,000-exercise sample and on the validation samples; the estimates above come from it.
- `submit` and `collect` have **not** been run against the live API. Step 0 is their first real test, which is one reason it is small.
- Requests with a refused or cut-off answer are written to `errors.jsonl`, and their ids to `retry_ids.txt` for a follow-up run with `--ids`.

## Human coding

The validation samples need two people and roughly 20 to 28 hours each for 840 exercises and 421 objectives. Sheets and instructions are in `gold/`. This costs no API credits.
