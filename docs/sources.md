# Sources and what their terms say

Checked 10 and 11 December 2026. "Read" below means the file or page itself was read during this project; anything not read is marked.

## 1. OpenStax book repositories on GitHub (used)

**What it holds.** OpenStax keeps the editable source of each textbook in a public repository named `openstax/osbooks-…`. A repository has one or more books (`collections/*.collection.xml`), the book's sections as CNXML files (`modules/m…/index.cnxml`), media, and a licence file. Objectives are written into each section; exercises sit in the section that teaches them or in end-of-chapter sections.

**How it was collected.** The list of repositories came from GitHub's repository search for the `openstax` organisation, leaving out template and playground repositories (53 remain). Each was fetched with `git clone --depth 1` limited to the `collections`, `modules` and `META-INF` folders. No web pages were crawled. `data/source_manifest.json` records the commit, commit date and retrieval time of every repository, so the collection can be repeated exactly. Source commits date from 4 December 2025 to 10 December 2026.

**Robots file and terms.** A robots file governs web crawlers; this collection used git, the channel GitHub offers for copying public repositories, and fetched no GitHub web pages. GitHub's terms of service were not re-read for this project.

**Licence and redistribution.** Read in every repository: the `LICENSE` file and the licence named in each book's own metadata. Taking the stricter where the two differ, 72 books are CC BY-NC-SA 4.0 and 15 are CC BY 4.0. Both licences allow copying and adaptation with attribution; NC-SA adds non-commercial use only and the same licence for adaptations. Three books have a licence file and metadata that disagree (`introduction-business-2e`, `makroekonomia-podstawy`, `psychologia`).

OpenStax's help centre article on licensing (read through a page fetch on 10 December 2026) says its textbooks are under CC BY-NC-SA, that reuse should "credit OpenStax, include the book title, and link to the free version", and that commercial use needs permission. Many titles were formerly CC BY; anyone holding an older copy of this dataset's sources should check the licence at the commit they used.

**Use with AI tools.** The preview of OpenStax's FAQ on AI tools (read on 10 December 2026) says its content "may be used with AI tools for noncommercial educational purposes" if the book licence is followed, attribution is given and adaptations are shared under the same licence. The rest of that FAQ entry, which begins "Do not upload…", was cut off in the copy that could be read. **Read the full entry before the labelling step sends book text to a language-model API.**

## 2. openstax.org, the reading site (not used, could not be reached)

**What it holds.** The same books rendered as web pages.

**Status.** Closed from the workspace this was built in: the network settings there do not allow the host. Its robots file and site terms were therefore **not read**, and nothing was collected from it. The dataset does not depend on it. The "free version" links in `books.csv` follow the address pattern given in the repositories' README files and were not opened.

## 3. OpenStax Exercises, the separate exercise bank (not used)

**What it holds.** Homework and test-bank exercises that books pull in by reference. In the book source these appear only as placeholders (a link to an exercise tag), with no text.

**Status.** Not collected. 18,518 exercise rows in `items.jsonl.gz` are such placeholders (`text_in_source` is false, and the tag is in `embedded_exercise_refs`). No attempt was made to reach the exercise bank, and its terms were not read. Adding these would need a separate check of that service's terms.

## 4. Related public datasets (read for positioning, not ingested)

Details as read on their abstract or dataset pages on 10 December 2026.

| Work | What it has | What it lacks for this question |
|---|---|---|
| OpenStaxQA (arXiv 2510.06239) | About 18,300 problem and solution pairs from 43 OpenStax books, scraped from the site | No objectives, no cognitive-level codes |
| OpenBallast `ballast-t2` (Hugging Face) | About 90,000 passage chunks from OpenStax repositories at pinned commits | Passages, not exercises; no codes |
| EduQG (arXiv 2210.06104) | About 3,400 multiple-choice questions from OpenStax books | One format, no objectives |
| Pooled Bloom-labelled question sets (arXiv 2606.13684) | 4,179 questions with Bloom levels from five public sets | Small, no link to objectives |
| Kowalski, Koleci & McDonald 2024, *Education Sciences* 14(9):943 | 425 hand-coded objectives from one course | One course at one institution |
| BEA 2025 paper 2025.bea-1.32 | Maps learning objectives in course descriptions to Bloom levels | Objectives only, no exercises |

No public dataset was found that links objectives to the exercises of the same section at this scale. That search was not exhaustive.

## People in the data

The source files name book authors and contributors in their metadata. Those names were not collected. Exercises sometimes mention real public figures or invented characters as part of a problem; these are textbook content, not data about people.
