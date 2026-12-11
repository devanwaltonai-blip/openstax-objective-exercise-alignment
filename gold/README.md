# Human validation sample

600 core exercises and 300 English objectives, drawn by `pipeline/05_gold_sample.py` (seed 20261211) from version 0.2 of the data, stratified by discipline. The sample was redrawn when version 0.2 replaced version 0.1; no coding had started, so nothing was lost. The 120 exercises used in the pilot are excluded.

## For coders

1. Read `pipeline/codebook_prompt.md` (exercises) and `pipeline/codebook_objectives_prompt.md` (objectives). These are the same instructions the language models receive.
2. Each coder takes one sheet of each kind: coder A the `_A` files, coder B the `_B` files. The rows are the same but in a different order. Do not look at the other coder's sheet or at any model labels until both are finished.
3. Fill the blank columns using the exact values in the codebook. For `objectives`, write the objective numbers separated by semicolons (for example `1;3`), or leave empty. For yes/no columns write `true` or `false`.
4. Code 30 rows each, compare, talk through differences, then code the rest without conferring.

## After coding

```bash
python3 pipeline/05_gold_sample.py to-jsonl gold/coder_sheet_items_A.csv gold/items_A.jsonl --annotator "coder A"
python3 pipeline/05_gold_sample.py to-jsonl gold/coder_sheet_items_B.csv gold/items_B.jsonl --annotator "coder B"
python3 pipeline/06_agreement.py gold/items_A.jsonl gold/items_B.jsonl --out gold/agreement_items_A_vs_B.json
```

Settle disagreements by discussion and save the settled codes as `gold/items_reference.jsonl`. `gold_items_key.csv` and `gold_objectives_key.csv` hold the stratum and sampling weight of every row.
