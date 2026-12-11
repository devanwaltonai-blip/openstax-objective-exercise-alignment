# Licence

## Data

The files under `data/`, `gold/`, `runs/` and `docs/sample.json` contain text taken from OpenStax textbooks, plus structure and codes added by this project.

- The textbook text remains under the licence of the book it comes from. Every row of `items.jsonl.gz` and `objectives.jsonl.gz` has a `license` field, and `books.csv` gives the licence, the source commit and an attribution line for each book. At the commits used here, 72 books are under Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International and 15 under Creative Commons Attribution 4.0 International.
- The dataset as a whole, including the added structure and codes, is released under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)**: https://creativecommons.org/licenses/by-nc-sa/4.0/. The share-alike term of the source books requires this for adaptations of their text.
- Rows whose `license` is `CC-BY-4.0` may be reused under CC BY 4.0 if you take only those rows.

When you reuse the data: credit OpenStax, name the book, link to its free version, say that changes were made (text was extracted from the book source, flattened to plain text and coded), and keep the same licence for NC-SA material. Commercial use of NC-licensed text needs permission from OpenStax.

For three books (`introduction-business-2e`, `makroekonomia-podstawy`, `psychologia`) the repository's licence file and the book's own metadata disagree; the stricter licence (CC BY-NC-SA 4.0) is recorded here.

## Code

The scripts under `pipeline/` were written for this project. A code licence has not been chosen yet; until one is added, the code is shared for inspection only.

## No endorsement

OpenStax and Rice University did not take part in this project and do not endorse it.
