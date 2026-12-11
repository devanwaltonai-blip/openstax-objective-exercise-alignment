#!/usr/bin/env python3
"""Step 3. Build the release tables and the annotation queue from the parsed tables.

Adds: discipline, licence per item, duplicate groups, candidate objectives per item, core-set flag,
attribution strings. Writes gzip JSON Lines + CSV, a stratified sample for eyeballing, and stats.json.

Usage: python3 03_build_dataset.py --parsed data/parsed --out data/v0.1
"""
import re, argparse, collections, csv, gzip, json, pathlib, random

DISCIPLINE = {  # repo short name -> (discipline, subject)
    "additive-manufacturing": ("engineering_tech", "additive manufacturing"),
    "american-government": ("social_science", "political science"),
    "anatomy-physiology": ("life_science", "anatomy and physiology"),
    "astronomy": ("physical_science", "astronomy"),
    "biology-bundle": ("life_science", "biology"),
    "business-ethics": ("business", "business ethics"),
    "business-law": ("business", "business law"),
    "calculo-bundle": ("mathematics", "calculus"),
    "calculus-bundle": ("mathematics", "calculus"),
    "chemistry-bundle": ("physical_science", "chemistry"),
    "college-algebra-bundle": ("mathematics", "algebra and precalculus"),
    "college-physics-bundle": ("physical_science", "physics"),
    "college-success-bundle": ("college_success", "college success"),
    "contemporary-mathematics": ("mathematics", "contemporary mathematics"),
    "entrepreneurship": ("business", "entrepreneurship"),
    "fisica-universitaria-bundle": ("physical_science", "physics"),
    "fizyka-bundle": ("physical_science", "physics"),
    "foundations-information-systems": ("computing", "information systems"),
    "introduccion-estadistica-bundle": ("mathematics", "statistics"),
    "introduction-anthropology": ("social_science", "anthropology"),
    "introduction-business": ("business", "business"),
    "introduction-intellectual-property": ("business", "intellectual property"),
    "introduction-philosophy": ("humanities", "philosophy"),
    "introduction-political-science": ("social_science", "political science"),
    "introduction-python-programming": ("computing", "programming"),
    "introduction-sociology": ("social_science", "sociology"),
    "introductory-statistics-bundle": ("mathematics", "statistics"),
    "life-liberty-and-pursuit-happiness": ("humanities", "US history"),
    "lifespan-development": ("social_science", "developmental psychology"),
    "makroekonomia": ("social_science", "economics"),
    "microbiology": ("life_science", "microbiology"),
    "mikroekonomia": ("social_science", "economics"),
    "neuroscience": ("life_science", "neuroscience"),
    "nursing-external-bundle": ("health", "nursing"),
    "organic-chemistry": ("physical_science", "organic chemistry"),
    "physics": ("physical_science", "physics"),
    "prealgebra-bundle": ("mathematics", "developmental mathematics"),
    "precalculo": ("mathematics", "algebra and precalculus"),
    "principles-accounting-bundle": ("business", "accounting"),
    "principles-data-science": ("computing", "data science"),
    "principles-economics-bundle": ("social_science", "economics"),
    "principles-finance": ("business", "finance"),
    "principles-marketing": ("business", "marketing"),
    "principles-of-management-bundle": ("business", "management"),
    "psychologia": ("social_science", "psychology"),
    "psychology": ("social_science", "psychology"),
    "quimica-bundle": ("physical_science", "chemistry"),
    "statistics": ("mathematics", "statistics"),
    "university-physics-bundle": ("physical_science", "physics"),
    "us-history": ("humanities", "US history"),
    "workplace-software-skills": ("computing", "workplace software"),
    "world-history": ("humanities", "world history"),
    "writing-guide": ("humanities", "writing"),
}

def lic_code(url, file_first_line):
    """Licence per book. Where the collection metadata and the repo LICENSE file disagree, keep the stricter one."""
    u = (url or "").lower()
    f = (file_first_line or "").lower()
    by_meta = "by-nc-sa" if "by-nc-sa" in u else ("by" if "/by/" in u else None)
    by_file = "by-nc-sa" if "noncommercial" in f else ("by" if f.startswith("attribution") else None)
    codes = {c for c in (by_meta, by_file) if c}
    if not codes:
        return "unknown", False
    conflict = len(codes) > 1
    return ("CC-BY-NC-SA-4.0" if "by-nc-sa" in codes else "CC-BY-4.0"), conflict

def read(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]

def wgz(path, rows):
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

# Leading-verb heuristic for objectives: a deliberately crude, free baseline to compare model and
# human codes against. Verb lists follow the process categories of Anderson & Krathwohl (2001).
VERB_BLOOM = {
    "remember": "define list name state identify recognize recall label locate match enumerate know cite select memorize",
    "understand": "describe explain discuss summarize classify compare contrast interpret give provide outline paraphrase restate "
                  "illustrate relate translate express characterize detail articulate understand comprehend grasp predict estimate "
                  "categorize trace infer review appreciate learn",
    "apply": "use apply calculate solve find determine compute graph simplify add subtract multiply divide convert perform "
             "demonstrate factor show write draw sketch plot implement utilize employ model complete measure round approximate "
             "insert format derive read",
    "analyze": "analyze examine investigate differentiate distinguish decompose organize correlate deconstruct diagnose",
    "evaluate": "evaluate assess critique justify judge defend argue prioritize verify test recommend appraise",
    "create": "create design develop construct compose generate propose formulate build produce plan devise modify adapt "
              "integrate combine",
}
VERB_LEVEL = {v: lvl for lvl, vs in VERB_BLOOM.items() for v in vs.split()}
LEVELS = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
SKIP = {"correctly", "briefly", "accurately", "clearly", "critically", "successfully", "effectively", "and", "or", "then", "to"}

def verb_heuristic(text):
    """Returns (lead_verb, verbs_in_leading_phrase, level_of_lead_verb, highest_level_in_leading_phrase)."""
    toks = re.findall(r"[A-Za-z']+", text.lower())[:8]
    verbs = []
    for t in toks:
        if t in SKIP:
            continue
        if t in VERB_LEVEL:
            verbs.append(t)
        else:
            break
    if not verbs:
        return None, [], None, None
    return verbs[0], verbs, VERB_LEVEL[verbs[0]], max((VERB_LEVEL[v] for v in verbs), key=LEVELS.index)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parsed", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20261210)
    a = ap.parse_args()
    P = pathlib.Path(a.parsed); O = pathlib.Path(a.out); O.mkdir(parents=True, exist_ok=True)
    books, sections = read(P / "books.jsonl"), read(P / "sections.jsonl")
    objectives, items = read(P / "objectives.jsonl"), read(P / "items.jsonl")

    bk = {}
    for b in books:
        code, conflict = lic_code(b.get("license_url"), b.get("repo_license_file"))
        short = b["repo"].split("/")[-1].replace("osbooks-", "")
        b["repo_short"] = short
        b["license"] = code; b["license_sources_disagree"] = conflict
        b["discipline"], b["subject"] = DISCIPLINE.get(short, ("other", "other"))
        b["attribution"] = (f"{b['title']}. OpenStax, Rice University. Licensed under {code}. "
                            f"Source: {b['source_url']}. Free version: https://openstax.org/details/books/{b['slug']}")
        bk[b["slug"]] = b

    # chapter position of each module (first book that uses it)
    pos = {}
    for s in sections:
        pos.setdefault((s["repo"], s["module_id"]), s)
    lo_by_mod = collections.defaultdict(list)
    for o in objectives:
        b = bk[o["book_slugs"][0]]
        o["language"] = b["language"]; o["discipline"] = b["discipline"]; o["subject"] = b["subject"]; o["license"] = b["license"]
        lo_by_mod[(o["repo"], o["module_id"])].append(o["objective_id"])
        if o["language"] == "en":
            o["lead_verb"], o["leading_verbs"], o["bloom_verb_heuristic"], o["bloom_verb_heuristic_max"] = verb_heuristic(o["objective_text"])
        else:
            o["lead_verb"], o["leading_verbs"], o["bloom_verb_heuristic"], o["bloom_verb_heuristic_max"] = None, [], None, None

    # duplicate groups (same normalised instruction + problem text, within a language)
    groups = collections.defaultdict(list)
    for it in items:
        b = bk[it["book_slugs"][0]]
        it["language"] = b["language"]; it["discipline"] = b["discipline"]; it["subject"] = b["subject"]
        it["license"] = "CC-BY-NC-SA-4.0" if any(bk[s]["license"] == "CC-BY-NC-SA-4.0" for s in it["book_slugs"]) else b["license"]
        s = pos.get((it["repo"], it["module_id"]), {})
        it["chapter_number"] = s.get("chapter_number"); it["chapter_title"] = s.get("chapter_title")
        it["position_in_chapter"] = s.get("position_in_chapter")
        it["candidate_objective_ids"] = lo_by_mod.get((it["repo"], it["module_id"]), [])
        if it["problem_sha1"]:
            groups[(it["language"], it["problem_sha1"])].append(it)
    for (lang, h), g in groups.items():
        g.sort(key=lambda x: (0 if x["candidate_objective_ids"] else 1, x["item_id"]))
        for i, it in enumerate(g):
            it["dup_group"] = h[:12]; it["dup_group_size"] = len(g); it["is_group_representative"] = (i == 0)
    for it in items:
        if not it["problem_sha1"]:
            it["dup_group"] = None; it["dup_group_size"] = 0; it["is_group_representative"] = False
        it["in_core"] = bool(it["language"] == "en" and it["text_in_source"] and it["is_group_representative"])

    wgz(O / "items.jsonl.gz", items); wgz(O / "objectives.jsonl.gz", objectives); wgz(O / "sections.jsonl.gz", sections)
    with open(O / "books.csv", "w", newline="", encoding="utf-8") as f:
        cols = ["slug", "title", "language", "discipline", "subject", "license", "license_sources_disagree", "license_url",
                "repo_license_file", "repo", "source_commit", "source_commit_date", "source_url", "n_modules", "attribution"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(books)

    # annotation queue: core items, compact
    obj_text = {o["objective_id"]: o["objective_text"] for o in objectives}
    queue = []
    for it in items:
        if not it["in_core"]:
            continue
        queue.append({"item_id": it["item_id"], "book": bk[it["book_slugs"][0]]["title"], "subject": it["subject"],
                      "chapter_title": it["chapter_title"], "section_title": it["section_title"], "role": it["role"],
                      "group_titles": it["group_titles"], "instruction": it["instruction_text"],
                      "problem": it["problem_text"], "solution": (it["solution_text"] or "")[:1500] or None,
                      "objectives": [{"n": i + 1, "id": oid, "text": obj_text[oid]} for i, oid in enumerate(it["candidate_objective_ids"])]})
    wgz(O / "annotation_queue.jsonl.gz", queue)

    # stratified eyeball sample
    rnd = random.Random(a.seed)
    by = collections.defaultdict(list)
    for q in queue:
        by[q["subject"]].append(q)
    sample = []
    for subj in sorted(by):
        sample += rnd.sample(by[subj], min(10, len(by[subj])))
    with open(O / "sample_items.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["item_id", "book", "section_title", "role", "instruction", "problem", "solution", "objectives"])
        for q in sample:
            w.writerow([q["item_id"], q["book"], q["section_title"], q["role"], q["instruction"] or "", q["problem"],
                        q["solution"] or "", " || ".join(f"{o['n']}. {o['text']}" for o in q["objectives"])])

    core = [it for it in items if it["in_core"]]
    C = collections.Counter
    stats = {
        "books_total": len(books), "books_by_language": C(b["language"] for b in books),
        "books_by_license": C(b["license"] for b in books),
        "books_license_sources_disagree": [b["slug"] for b in books if b["license_sources_disagree"]],
        "sections_total": len(sections), "objectives_total": len(objectives),
        "objectives_by_language": C(o["language"] for o in objectives),
        "objectives_en_by_verb_heuristic": C((o["bloom_verb_heuristic"] or "no_leading_verb") for o in objectives if o["language"] == "en"),
        "items_total": len(items), "items_by_language": C(it["language"] for it in items),
        "items_text_not_in_source": sum(1 for it in items if not it["text_in_source"]),
        "items_en_with_text": sum(1 for it in items if it["language"] == "en" and it["text_in_source"]),
        "core_items": len(core),
        "core_items_with_candidate_objectives": sum(1 for it in core if it["candidate_objective_ids"]),
        "core_by_discipline": C(it["discipline"] for it in core), "core_by_role": C(it["role"] for it in core),
        "core_by_format_rule": C(it["format_rule"] for it in core), "core_by_license": C(it["license"] for it in core),
        "core_with_solution": sum(1 for it in core if it["has_solution"]),
        "core_with_math": sum(1 for it in core if it["has_math"]), "core_with_image": sum(1 for it in core if it["has_image"]),
        "core_chars_total": sum(len(it["instruction_text"] or "") + it["n_chars_problem"] for it in core),
        "queue_chars_total": sum(len(json.dumps(q, ensure_ascii=False)) for q in queue),
    }
    (O / "stats.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats, indent=1))

if __name__ == "__main__":
    main()
