# Human validation sample

Two samples, drawn by `pipeline/05_gold_sample.py` (seed 20261211), each stratified by discipline:

- **OpenStax:** 600 core exercises and 300 English objectives, drawn from version 0.2 of the data. The files have no prefix. They were left untouched when version 0.3 added a second publisher; every id is still in the data. 17 of the 300 objectives are now marked as copies of an objective in another edition, which does not affect coding. The 120 exercises used in the pilot are excluded.
- **Saylor Academy:** 240 core exercises and 121 objectives, drawn from version 0.3 with the same design. The files are prefixed `saylor_`. The objectives sheet has an extra column, `introduced_with`, for the sentence the book prints above the objective.

Model labels for the 240 Saylor Academy exercises already exist in `runs/inapp-stage1-saylor-validation/`, and 38 of them were labelled again in `runs/inapp-stage2-saylor-sections/`. Do not open either before both coders have finished.

Code both. Agreement should be reported for each publisher and for the two together, using the sampling weights in the key files.

## For coders

1. Read `pipeline/codebook_prompt.md` (exercises) and `pipeline/codebook_objectives_prompt.md` (objectives). These are the same instructions the language models receive.
2. Each coder takes one sheet of each kind from each sample: coder A the `_A` files, coder B the `_B` files. The rows are the same but in a different order. Do not look at the other coder's sheet or at any model labels until both are finished.
3. Fill the blank columns using the exact values in the codebook. For `objectives`, write the objective numbers separated by semicolons (for example `1;3`), or leave empty. For yes/no columns write `true` or `false`.
4. Code 30 rows each, compare, talk through differences, then code the rest without conferring.

## After coding

```bash
python3 pipeline/05_gold_sample.py to-jsonl gold/coder_sheet_items_A.csv gold/items_A.jsonl --annotator "coder A"
python3 pipeline/05_gold_sample.py to-jsonl gold/coder_sheet_items_B.csv gold/items_B.jsonl --annotator "coder B"
python3 pipeline/06_agreement.py gold/items_A.jsonl gold/items_B.jsonl --out gold/agreement_items_A_vs_B.json
```

Settle disagreements by discussion and save the settled codes as `gold/items_reference.jsonl`. `gold_items_key.csv` and `gold_objectives_key.csv` (and their `saylor_` counterparts) hold the stratum and sampling weight of every row. Run the same commands on the `saylor_` sheets.
