# Licence

## Data

The files under `data/`, `gold/`, `runs/` and `docs/sample.json` contain text taken from open textbooks, plus structure and codes added by this project.

- The textbook text remains under the licence of the book it comes from. Every row of `items.jsonl.gz`, `objectives.jsonl.gz` and `key_terms.jsonl.gz` has a `license` field, and `books.csv` gives the publisher, the licence, the source commit and an attribution line for each book. At the commits used here:
  - OpenStax: 72 books under Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International and 15 under Creative Commons Attribution 4.0 International.
  - Saylor Academy: 82 books under Creative Commons Attribution-NonCommercial-ShareAlike 3.0.
- The dataset as a whole, including the added structure and codes, is released under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)**: https://creativecommons.org/licenses/by-nc-sa/4.0/. The share-alike term of the source books requires this kind of licence for adaptations of their text, and version 3.0 of that licence allows adaptations to be shared under a later version of the same licence.
- Rows whose `license` is `CC-BY-4.0` may be reused under CC BY 4.0 if you take only those rows.

### Reusing OpenStax rows

Credit OpenStax, name the book, link to its free version, say that changes were made (text was extracted from the book source, flattened to plain text and coded), and keep the same licence for NC-SA material. Commercial use of NC-licensed text needs permission from OpenStax.

OpenStax's help article on AI tools says its books may not be used to train large language models, or be put into large language models or generative AI products, without OpenStax's permission, and asks to be contacted about large-scale use with AI. That condition comes from OpenStax, not from this project, and it travels with the OpenStax rows. See [sources](docs/sources.md).

For three books (`introduction-business-2e`, `makroekonomia-podstawy`, `psychologia`) the repository's licence file and the book's own metadata disagree; the stricter licence (CC BY-NC-SA 4.0) is recorded here.

### Reusing Saylor Academy rows

Each of these books carries this statement on its licence page: "This text was adapted by Saylor Academy under a Creative Commons Attribution-NonCommercial-ShareAlike 3.0 License without attribution as requested by the work's original creator or licensor." The page asks for the citation "Publisher: Saylor Academy, Year Published: 2012".

Credit the book by its title, Saylor Academy and 2012, repeat the statement above, say that changes were made, and keep a non-commercial share-alike licence. Do not add the names of the original publisher or authors: the licence lets a licensor ask for its name to be removed, and that request has been made. This dataset does not record those names, and element ids taken from the source are stored without the leading token that can carry one.

## Code

The scripts under `pipeline/` were written for this project. A code licence has not been chosen yet; until one is added, the code is shared for inspection only.

## No endorsement

OpenStax, Rice University and Saylor Academy did not take part in this project and do not endorse it.
