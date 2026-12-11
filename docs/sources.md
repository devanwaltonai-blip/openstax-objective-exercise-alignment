# Sources and what their terms say

Checked 10 and 11 December 2026. The dataset has two sources: sources 1 and 2 below. "Read" below means the file or page itself was read during this project; anything not read is marked.

## 1. OpenStax book repositories on GitHub (used)

**What it holds.** OpenStax keeps the editable source of each textbook in a public repository named `openstax/osbooks-…`. A repository has one or more books (`collections/*.collection.xml`), the book's sections as CNXML files (`modules/m…/index.cnxml`), media, and a licence file. Objectives are written into each section; exercises sit in the section that teaches them or in end-of-chapter sections.

**How it was collected.** The list of repositories came from GitHub's repository search for the `openstax` organisation, leaving out template and playground repositories (53 remain). Each was fetched with `git clone --depth 1` limited to the `collections`, `modules` and `META-INF` folders. No web pages were crawled. `data/source_manifest.json` records the commit, commit date and retrieval time of every repository, so the collection can be repeated exactly. Source commits date from 4 December 2025 to 10 December 2026.

**Robots file and terms.** A robots file governs web crawlers; this collection used git, the channel GitHub offers for copying public repositories, and fetched no GitHub web pages. GitHub's terms of service were not re-read for this project.

**Licence and redistribution.** Read in every repository: the `LICENSE` file and the licence named in each book's own metadata. Taking the stricter where the two differ, 72 books are CC BY-NC-SA 4.0 and 15 are CC BY 4.0. Both licences allow copying and adaptation with attribution; NC-SA adds non-commercial use only and the same licence for adaptations. Three books have a licence file and metadata that disagree (`introduction-business-2e`, `makroekonomia-podstawy`, `psychologia`).

OpenStax's help centre article on licensing (read through a page fetch on 10 December 2026) says its textbooks are under CC BY-NC-SA, that reuse should "credit OpenStax, include the book title, and link to the free version", and that commercial use needs permission. Many titles were formerly CC BY; anyone holding an older copy of this dataset's sources should check the licence at the commit they used.

**Use with AI tools.** OpenStax's help article "Using OpenStax Content with AI Tools" was read on 11 December 2026 through a page fetch that returns short quotations and a paraphrase, so the wording below is a paraphrase except where quoted. It says OpenStax content "may be used with AI tools for noncommercial educational purposes" such as summarising, adapting, making study materials and translating, with attribution and the same licence for adaptations. It says the books state that "the content may not be used to train large language models", or be put into large language models or generative AI products, without OpenStax's permission. Before uploading substantial amounts to an AI service it asks people to "verify the licensing and AI use notice for the specific book" and to confirm that the provider will not use the content for training. For model training, for building content into a generative AI product and for other large-scale use it says to "contact OpenStax for permission or additional guidance". The article gives no threshold for "substantial" and does not mention research datasets or text mining. The notice inside the books is not in the git sources this dataset was built from and was not read.

What follows from this for the dataset: (a) anyone reusing OpenStax rows should not train a language model on them without OpenStax's permission, and the licence file says so; (b) labelling the OpenStax exercises with a language model is on hold until the author has checked their AI provider's training policy and has OpenStax's answer or has decided how the article applies ([run book](credit_plan.md)); (c) the 120 OpenStax exercises of the December pilot were coded by a language model before this article had been read in full.

## 2. Saylor Academy's textbook archive on GitHub (used, added in version 0.3)

**What it holds.** Saylor Academy keeps an archive of openly licensed college textbooks that it republished in 2012, one public repository per book, named `saylordotorg/text_…`. Each repository holds the book as web pages: a contents page and one page per section. A section page states its learning objectives in a marked block, and prints its exercises in marked blocks ("Exercises", "Key Takeaways and Exercises", "Try It!", question-and-answer sets with answers in the mathematics and chemistry books). Key terms and their definitions are marked in the margin.

**How it was collected.** The list of 91 repositories came from GitHub's repository list for the `saylordotorg` organisation, keeping the names that begin `text_`. Each was fetched with a shallow git clone limited to the top-level HTML pages and the README. No web pages were crawled. `data/source_manifest_saylor.json` records the commit and commit date of every repository; source commits date from 17 March 2015 to 26 August 2021, and the copies were retrieved on 11 December 2026.

**What was kept.** 82 of the 91 books. Nine state no objectives and print no exercises, so they have nothing this dataset records: `text_building-strategy-and-performance`, `text_corporate-governance`, `text_developing-new-products-and-services`, `text_focusing-on-organizational-change`, `text_fundamentals-of-global-strategy`, `text_growth-and-competitive-strategy-in-3-circles`, `text_leading-with-cultural-intelligence`, `text_mastering-public-relations` and `text_principles-of-managerial-economics`.

**Licence and redistribution.** Read in every repository: the book's licence page. All 91 carry the same statement, that the book is under a Creative Commons Attribution-NonCommercial-ShareAlike 3.0 licence. One licence page was read in full; all 91 were then checked by program for the same licence statement, and all 91 matched. The READMEs hold only the repository name and the book title.

**The attribution request.** Each licence page says the text "was adapted by Saylor Academy under a Creative Commons Attribution-NonCommercial-ShareAlike 3.0 License without attribution as requested by the work's original creator or licensor", and gives the citation "Publisher: Saylor Academy, Year Published: 2012". The CC licences let a licensor ask for its name to be removed from copies and adaptations. This dataset follows that request:

- books are credited by title, Saylor Academy and 2012, with the statement above (`attribution` in `books.csv`);
- the original publisher and authors are not named anywhere in the data or documentation;
- element ids copied from the pages are stored without their book-specific leading token, which in the source can carry a name. Ids that had no chapter marker to keep are replaced by a short hash.

The text itself is unchanged, including places where the source prints "[citation redacted per publisher request]".

**Robots file and terms.** As for source 1: collection used git only, and GitHub's terms of service were not re-read. Saylor Academy's own website was not visited, and its site terms were not read.

**Use with AI tools.** None of the 91 licence pages mentions AI tools, machine learning or text mining (checked by program), and the READMEs say nothing on it. The labelling step gives this text to a commercial language model for a non-commercial research use and publishes the labels under a share-alike non-commercial licence; whether that needs anything further is a judgement for the dataset's authors.

**Age.** The content dates from 2012 or earlier. It is older than the OpenStax books, and some facts in it (law, technology, economic figures) are out of date. That does not affect the objective-to-exercise relation the dataset studies, but it matters for any reuse of the text for teaching.

## 3. openstax.org, the reading site (not used, could not be reached)

**What it holds.** The same books rendered as web pages.

**Status.** Closed from the workspace this was built in: the network settings there do not allow the host. Its robots file and site terms were therefore **not read**, and nothing was collected from it. The dataset does not depend on it. The "free version" links in `books.csv` follow the address pattern given in the repositories' README files and were not opened.

## 4. OpenStax Exercises, the separate exercise bank (not used)

**What it holds.** Homework and test-bank exercises that books pull in by reference. In the book source these appear only as placeholders (a link to an exercise tag), with no text.

**Status.** Not collected. 18,518 exercise rows in `items.jsonl.gz` are such placeholders (`text_in_source` is false, and the tag is in `embedded_exercise_refs`). No attempt was made to reach the exercise bank, and its terms were not read. Adding these would need a separate check of that service's terms.

## 5. Other open textbooks considered for version 0.3 (not used)

- **Books written in PreTeXt and kept on GitHub.** A code search found files that hold both an objectives block and an exercises block in roughly 47 repositories, among them university mathematics course materials and school mathematics books. They were left out of this version for three reasons: every one found is mathematics, which is already half the corpus; each has its own licence, and none was verified; and they need a third reader. They are the most promising next source.
- No other publisher was found whose books state objectives per section, print exercises in the text, carry an open licence that allows redistribution, and can be copied from a public repository. That search was not exhaustive, and sources that can only be collected by crawling a reading site were not pursued.

## 6. Related public datasets (read for positioning, not ingested)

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

The OpenStax source files name book authors and contributors in their metadata. Those names were not collected. The Saylor Academy pages were read for objectives, exercises and key terms only. Each licence page thanks a named person for maintaining the web version; that name was not collected, and ids that could carry a name were neutralised (see source 2). Exercises sometimes mention real public figures or invented characters as part of a problem; these are textbook content, not data about people.
