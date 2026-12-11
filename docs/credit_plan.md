# Labelling budget and run book

**Status: nothing has been spent.** The labelling step is the only part of the project that costs money, and it runs from your own machine with your own credentials.

## Before you start

- **Provider.** The credits are with Anthropic (confirmed 10 December 2026), which is what `pipeline/04_annotate.py` is written for.
- **Prices.** Standard prices per million tokens used here (input / output): `claude-opus-5-5` $4 / $20, `claude-sonnet-5-5` $2 / $10, `claude-haiku-5-5` $0.10 / $0.50, as listed on 3 November 2026. The Message Batches API bills at half of these. Check the current price page before a large run.
- **Token counts are estimates.** Input is estimated from character counts. Output is assumed at 170 tokens per exercise and 110 per objective, including the model's reasoning at low effort. The paid pilot in step 0 replaces these guesses with measured usage. If output runs at twice the assumption, the main pass costs about $290 instead of $172.
- **OpenStax's AI guidance.** Read the full FAQ entry mentioned in [sources](sources.md) before sending book text to an API.

## Plan for $500

| Step | What | Model | Estimate |
|---|---|---|---:|
| 0 | Paid pilot on about 400 exercises: measures real token use and checks the output | Opus 5.5 | $1 |
| 1 | Model labels for the human validation sample (600 exercises, 300 objectives) | Opus 5.5 | $4 |
| 2 | Main pass: all 68,401 core exercises | Opus 5.5 | $172 |
| 3 | Second independent pass: all core exercises, for model-to-model agreement | Sonnet 5.5 | $86 |
| 4 | Third, low-cost pass, to show how a small model compares | Haiku 5.5 | $4 |
| 5 | Objectives: all 16,183 English objectives, two models | Opus 5.5 and Sonnet 5.5 | $30 |
| 6 | Test-retest: repeat 5,000 exercises with the main model | Opus 5.5 | $13 |
| 7 | Re-code exercises where the two main passes differ, at higher effort | Opus 5.5 | $40 |
| | **Planned** | | **$350** |
| | Reserve for higher token use, retries and prompt changes | | $150 |

All figures use batch pricing and were re-estimated on the version 0.2 queue. Spanish and Polish exercises are not in the plan: the links to their English originals let English labels be carried over at no cost, and a direct pass over the 30,419 of them would cost roughly $75 more with the main model. Decision rule after step 0: if the measured cost of the main pass would exceed $250, run step 3 on a stratified 15,000-exercise sample instead of the whole set.

## What you need

- Python 3.10 or later and `pip install anthropic`.
- Credentials on your own machine: run `ant auth login` once (browser sign-in to the Claude Console), or set `ANTHROPIC_API_KEY` in your shell. Do not put a key in any file in this repository and do not paste it into a chat. If Claude Code warns that its own `/login` is expiring, run `/login` before `ant auth login`.
- About a day of elapsed time: batches usually finish within hours, and are allowed up to 24.

## Commands

Each run has three stages. `prepare` costs nothing and prints an estimate. `submit` refuses to send anything if the estimate is above the `--max-usd` you give. `collect` waits, downloads, validates and reports actual token use.

```bash
# Step 0: paid pilot
python3 pipeline/04_annotate.py prepare --queue data/v0.2/annotation_queue.jsonl.gz --run runs/pilot-opus --sample 400
python3 pipeline/04_annotate.py submit  --run runs/pilot-opus --max-usd 5
python3 pipeline/04_annotate.py collect --run runs/pilot-opus        # read usage.json, then rescale the estimates

# Step 1: model labels for the validation sample
python3 pipeline/04_annotate.py prepare --queue data/v0.2/annotation_queue.jsonl.gz --ids gold/gold_item_ids.txt --run runs/gold-items-opus
python3 pipeline/04_annotate.py prepare --task objectives --objectives data/v0.2/objectives.jsonl.gz --ids gold/gold_objective_ids.txt --run runs/gold-objectives-opus

# Step 2: main pass
python3 pipeline/04_annotate.py prepare --queue data/v0.2/annotation_queue.jsonl.gz --run runs/full-opus
python3 pipeline/04_annotate.py submit  --run runs/full-opus --max-usd 200
python3 pipeline/04_annotate.py collect --run runs/full-opus

# Step 3: second model
python3 pipeline/04_annotate.py prepare --queue data/v0.2/annotation_queue.jsonl.gz --run runs/full-sonnet --model claude-sonnet-5-5
# Step 5: objectives
python3 pipeline/04_annotate.py prepare --task objectives --objectives data/v0.2/objectives.jsonl.gz --run runs/objectives-opus

# Agreement between any two label files
python3 pipeline/06_agreement.py runs/full-opus/annotations.jsonl runs/full-sonnet/annotations.jsonl --out runs/agreement_opus_sonnet.json
```

## What has and has not been tested

- `prepare` has been run on the whole queue and on the validation sample; the estimates above come from it.
- `submit` and `collect` have **not** been run against the live API. Step 0 is their first real test, which is one reason it is small.
- Requests with a refused or cut-off answer are written to `errors.jsonl`, and their ids to `retry_ids.txt` for a follow-up run with `--ids`.

## Human coding

The validation sample needs two people and roughly 15 to 20 hours each for 600 exercises and 300 objectives. Sheets and instructions are in `gold/`. This costs no API credits.
