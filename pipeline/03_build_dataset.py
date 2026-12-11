#!/usr/bin/env python3
"""Step 3. Build the release tables and the annotation queue from the parsed tables of one or more publishers.

Adds: discipline, licence per item, duplicate groups, candidate objectives per item (from the section, or from
the chapter where the section states none), core-set flags per language, links between translated exercises and
their English originals, a word-overlap baseline for which objective an exercise matches, and attribution strings.
Writes gzip JSON Lines + CSV, a stratified sample for eyeballing, and stats.json.

Usage: python3 03_build_dataset.py --parsed parsed_openstax parsed_saylor --out data/v0.3
"""
import re, argparse, collections, csv, gzip, json, math, pathlib, random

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
_LAW = ("business", "business law"); _ECON = ("social_science", "economics"); _CHEM = ("physical_science", "chemistry")
_MGMT = ("business", "management"); _MKT = ("business", "marketing"); _WRITE = ("humanities", "writing")
DISCIPLINE.update({"saylor-" + k: v for k, v in {  # Saylor Academy archive, hand-assigned from the titles
    "a-history-of-the-united-states-vol-2": ("humanities", "US history"),
    "advanced-business-law-and-the-legal-environment": _LAW,
    "american-government-and-politics-in-the-information-age": ("social_science", "political science"),
    "business-communication-for-success": ("business", "business communication"),
    "business-english-for-success": _WRITE,
    "business-information-systems-design-an-app-for-that": ("computing", "information systems"),
    "business-law-and-the-legal-environment-emba-edition": _LAW,
    "business-law-and-the-legal-environment-macc-edition": _LAW,
    "business-law-and-the-legal-environment-v1.0": _LAW,
    "business-law-and-the-legal-environment-v1.0-a": _LAW,
    "college-success": ("college_success", "college success"),
    "criminal-law": ("social_science", "criminal law"),
    "economics-theory-through-applications": _ECON,
    "emarketing-the-essential-guide-to-online-marketing": _MKT,
    "essentials-of-geographic-information-systems": ("computing", "geographic information systems"),
    "essentials-of-nutrition-a-functional-approach": ("health", "nutrition"),
    "exploring-business": ("business", "business"),
    "exploring-business-v2.0": ("business", "business"),
    "exploring-perspectives-a-concise-guide-to-analysis": _WRITE,
    "financial-accounting": ("business", "accounting"),
    "foundations-of-business-law-and-the-legal-environment": _LAW,
    "foundations-of-music-theory": ("humanities", "music"),
    "general-chemistry-principles-patterns-and-applications-v1.0": _CHEM,
    "general-chemistry-principles-patterns-and-applications-v1.0m": _CHEM,
    "government-regulation-and-the-legal-environment-of-business": _LAW,
    "handbook-for-writers": _WRITE,
    "how-to-use-microsoft-excel-v1.0": ("computing", "workplace software"),
    "how-to-use-microsoft-excel-v1.1": ("computing", "workplace software"),
    "human-relations": _MGMT,
    "human-resource-management": _MGMT,
    "information-systems-a-managers-guide-to-harnessing-technology-v1.0": ("computing", "information systems"),
    "information-systems-a-managers-guide-to-harnessing-technology-v2.0": ("computing", "information systems"),
    "intermediate-algebra": ("mathematics", "algebra and precalculus"),
    "international-business": ("business", "international business"),
    "international-economics-theory-and-policy": _ECON,
    "international-finance-theory-and-policy": _ECON,
    "international-trade-theory-and-policy": _ECON,
    "introduction-to-contracts-sales-and-product-liability": _LAW,
    "introduction-to-economic-analysis": _ECON,
    "introduction-to-psychology": ("social_science", "psychology"),
    "introduction-to-the-law-of-property-estate-planning-and-insurance": _LAW,
    "introductory-chemistry": _CHEM,
    "introductory-statistics": ("mathematics", "statistics"),
    "launch-advertising-and-promotion-in-real-time": _MKT,
    "law-for-entrepreneurs": _LAW,
    "law-of-commercial-transactions": _LAW,
    "legal-aspects-of-corporate-management-and-finance": _LAW,
    "legal-aspects-of-marketing-and-sales": _LAW,
    "macroeconomics-theory-through-applications": _ECON,
    "managerial-accounting": ("business", "accounting"),
    "mastering-strategic-management": _MGMT,
    "microeconomics-theory-through-applications": _ECON,
    "money-and-banking-v2.0": _ECON,
    "organizational-behavior-v1.1": _MGMT,
    "personal-finance": ("business", "finance"),
    "principles-of-economics-v2.0": _ECON,
    "principles-of-macroeconomics-v1.0": _ECON,
    "principles-of-macroeconomics-v1.1": _ECON,
    "principles-of-macroeconomics-v2.0": _ECON,
    "principles-of-management-v1.1": _MGMT,
    "principles-of-marketing-v2.0": _MKT,
    "principles-of-microeconomics-v2.0": _ECON,
    "principles-of-social-psychology": ("social_science", "psychology"),
    "principles-of-sociological-inquiry-qualitative-and-quantitative-methods": ("social_science", "sociology"),
    "project-management-from-simple-to-complex-v1.1": ("business", "project management"),
    "research-methods-in-psychology": ("social_science", "psychology"),
    "risk-management-for-enterprises-and-individuals": ("business", "finance"),
    "six-steps-to-job-search-success": ("college_success", "career planning"),
    "small-business-management-in-the-21st-century": ("business", "entrepreneurship"),
    "social-problems-continuity-and-change": ("social_science", "sociology"),
    "sociology-understanding-and-changing-the-social-world-comprehensive-edition": ("social_science", "sociology"),
    "stand-up-speak-out-the-practice-and-ethics-of-public-speaking": ("humanities", "communication"),
    "sustainability-innovation-and-entrepreneurship": ("business", "entrepreneurship"),
    "the-basics-of-general-organic-and-biological-chemistry": _CHEM,
    "the-business-ethics-workshop": ("business", "business ethics"),
    "the-legal-and-ethical-environment-of-business": _LAW,
    "the-power-of-selling": _MKT,
    "the-sustainable-business-case-book": ("business", "business"),
    "understanding-media-and-culture-an-introduction-to-mass-communication": ("humanities", "communication"),
    "world-regional-geography-people-places-and-globalization": ("social_science", "geography"),
    "writing-about-literature-through-theory": ("humanities", "literature"),
    "writing-for-success": _WRITE,
}.items()})
PUBLISHER_ORDER = {"OpenStax": 0, "Saylor Academy": 1}   # decides which copy of a duplicated exercise represents its group

# Translated books keep the exercise ids of the English book they were translated from.
TRANSLATION_OF = {
    "calculo-bundle": "calculus-bundle", "fisica-universitaria-bundle": "university-physics-bundle",
    "fizyka-bundle": "university-physics-bundle", "quimica-bundle": "chemistry-bundle",
    "precalculo": "college-algebra-bundle", "introduccion-estadistica-bundle": "introductory-statistics-bundle",
    "psychologia": "psychology", "mikroekonomia": "principles-economics-bundle",
    "makroekonomia": "principles-economics-bundle",
}
MAX_CHAPTER_CANDIDATES = 40  # a chapter with more section objectives than this is not offered as a candidate set

def tokens(text, lang):
    toks = re.findall(r"[^\W\d_]{2,}", (text or "").lower())
    if lang == "en":  # crude suffix stripping so that "solving" meets "solve"
        out = []
        for t in toks:
            for suf in ("ing", "ed", "es", "s", "e"):
                if len(t) > len(suf) + 3 and t.endswith(suf):
                    t = t[: -len(suf)]
                    break
            out.append(t)
        return out
    return toks

def tfidf(toks, idf):
    tf = collections.Counter(toks)
    v = {t: (1 + math.log(c)) * idf.get(t, 0.0) for t, c in tf.items()}
    n = math.sqrt(sum(x * x for x in v.values()))
    return {t: x / n for t, x in v.items()} if n else {}

def cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())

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
    ap.add_argument("--parsed", required=True, nargs="+", help="one folder of parsed tables per publisher")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20261210)
    a = ap.parse_args()
    O = pathlib.Path(a.out); O.mkdir(parents=True, exist_ok=True)
    books, sections, objectives, items, key_terms = [], [], [], [], []
    for d in a.parsed:
        P = pathlib.Path(d)
        books += read(P / "books.jsonl"); sections += read(P / "sections.jsonl")
        objectives += read(P / "objectives.jsonl"); items += read(P / "items.jsonl")
        key_terms += read(P / "key_terms.jsonl") if (P / "key_terms.jsonl").exists() else []

    bk = {}
    for b in books:
        b.setdefault("publisher", "OpenStax")
        if b["publisher"] == "OpenStax":
            code, conflict = lic_code(b.get("license_url"), b.get("repo_license_file"))
            short = b["repo"].split("/")[-1].replace("osbooks-", "")
            b["attribution"] = (f"{b['title']}. OpenStax, Rice University. Licensed under {code}. "
                                f"Source: {b['source_url']}. Free version: https://openstax.org/details/books/{b['slug']}")
        else:   # the parser read the licence from the book's own licence page
            code, conflict, short = b["license"], False, b["slug"]
            # These books ask not to be attributed to their original creators: the statement is passed on as written.
            b["attribution"] = (f"{b['title']}. {b['publisher']}, 2012. {b['license_statement']} "
                                f"Licensed under {code}. Source: {b['source_url']}")
        b["repo_short"] = short
        b["license"] = code; b["license_sources_disagree"] = conflict
        b["discipline"], b["subject"] = DISCIPLINE.get(short, ("other", "other"))
        assert b["slug"] not in bk, b["slug"]
        bk[b["slug"]] = b
    def strictest(slugs):
        lic = [bk[s]["license"] for s in slugs]
        return next((l for l in lic if "NC-SA" in l), lic[0])

    # chapter position of each module (first book that uses it)
    pos = {}
    for s in sections:
        pos.setdefault((s["repo"], s["module_id"]), s)
    def chapter_key(repo, mid):
        s = pos.get((repo, mid))
        if not s or s.get("chapter_number") is None:
            return None
        return (s["book_slug"], tuple(s.get("unit_titles") or []), s["chapter_number"])
    # A chapter opener sometimes lists the chapter's section titles where other books list objectives.
    # Those rows are kept and marked objective_form "topic", and are never offered as candidate objectives.
    norm = lambda t: re.sub(r"[\W_]+", " ", (t or "").lower()).strip()
    titles = collections.defaultdict(set)
    for s in sections:
        titles[s["repo"]].add(norm(s["section_title"]))
    by_opener = collections.defaultdict(list)
    for o in objectives:
        o["objective_form"] = "question" if o["objective_text"].rstrip().endswith("?") else "statement"
        if o["objective_source"] == "topics_block":   # a list headed "Topics", not objectives
            o["objective_form"] = "topic"
        o.setdefault("objective_lead_in", None)
        if o.get("objective_scope") == "chapter":
            by_opener[(o["repo"], o["module_id"])].append(o)
    for (repo, mid), objs in by_opener.items():
        hits = [norm(o["objective_text"]) in titles[repo] for o in objs]
        if sum(hits) >= 0.5 * len(objs):
            for o in objs:
                o["objective_form"] = "topic"
    lo_by_mod = collections.defaultdict(list)       # section-scope objectives of a module
    chap_lo = collections.defaultdict(list)         # objectives stated for the chapter as a whole
    chap_sec_lo = collections.defaultdict(list)     # all section-scope objectives of a chapter, in book order
    for o in objectives:
        b = bk[o["book_slugs"][0]]
        o["language"] = b["language"]; o["discipline"] = b["discipline"]; o["subject"] = b["subject"]; o["license"] = b["license"]
        o["publisher"] = b["publisher"]
        ck = chapter_key(o["repo"], o["module_id"])
        o["chapter_number"] = ck[2] if ck else None
        if o["objective_form"] == "topic":
            pass
        elif o.get("objective_scope") == "chapter":
            if ck:
                chap_lo[ck].append(o["objective_id"])
        else:
            lo_by_mod[(o["repo"], o["module_id"])].append(o["objective_id"])
        if o["language"] == "en":
            o["lead_verb"], o["leading_verbs"], o["bloom_verb_heuristic"], o["bloom_verb_heuristic_max"] = verb_heuristic(o["objective_text"])
        else:
            o["lead_verb"], o["leading_verbs"], o["bloom_verb_heuristic"], o["bloom_verb_heuristic_max"] = None, [], None, None
    # Copies of an objective: same wording under the same section title (other editions and recombined volumes of a
    # book). The first copy stands for the rest, so that labelling does not pay for the same objective twice.
    seen_obj = {}
    for o in sorted(objectives, key=lambda o: (PUBLISHER_ORDER.get(o["publisher"], 9), o["objective_id"])):
        k = (o["language"], norm(o["objective_text"]), norm(pos.get((o["repo"], o["module_id"]), {}).get("section_title")))
        o["duplicate_of_objective_id"] = seen_obj.get(k)
        seen_obj.setdefault(k, o["objective_id"])
    for s in sections:  # book order
        s["publisher"] = bk[s["book_slug"]]["publisher"]
        if pos[(s["repo"], s["module_id"])] is s:
            ck = chapter_key(s["repo"], s["module_id"])
            if ck:
                chap_sec_lo[ck] += lo_by_mod.get((s["repo"], s["module_id"]), [])

    # duplicate groups (same normalised instruction + problem text, within a language)
    groups = collections.defaultdict(list)
    for it in items:
        b = bk[it["book_slugs"][0]]
        it["language"] = b["language"]; it["discipline"] = b["discipline"]; it["subject"] = b["subject"]
        it["license"] = strictest(it["book_slugs"]); it["publisher"] = b["publisher"]
        s = pos.get((it["repo"], it["module_id"]), {})
        it["chapter_number"] = s.get("chapter_number"); it["chapter_title"] = s.get("chapter_title")
        it["position_in_chapter"] = s.get("position_in_chapter")
        # candidate objectives: the section's own; else the chapter's stated objectives; else, for a module with none
        # of its own (a chapter review, say), every section objective of its chapter
        ck = chapter_key(it["repo"], it["module_id"])
        cands, scope = lo_by_mod.get((it["repo"], it["module_id"]), []), "section"
        if not cands and ck and chap_lo.get(ck):
            cands, scope = chap_lo[ck], "chapter"
        if not cands and ck and 0 < len(chap_sec_lo.get(ck, [])) <= MAX_CHAPTER_CANDIDATES:
            cands, scope = chap_sec_lo[ck], "chapter_sections"
        it["candidate_objective_ids"] = list(cands)
        it["candidate_scope"] = scope if cands else None
        if it["problem_sha1"]:
            groups[(it["language"], it["problem_sha1"])].append(it)
    for (lang, h), g in groups.items():
        g.sort(key=lambda x: (PUBLISHER_ORDER.get(x["publisher"], 9),
                              {"section": 0, "chapter": 1, "chapter_sections": 2}.get(x["candidate_scope"], 3), x["item_id"]))
        for i, it in enumerate(g):
            it["dup_group"] = h[:12]; it["dup_group_size"] = len(g); it["is_group_representative"] = (i == 0)
    for it in items:
        if not it["problem_sha1"]:
            it["dup_group"] = None; it["dup_group_size"] = 0; it["is_group_representative"] = False
        it["core_set"] = it["language"] if (it["text_in_source"] and it["is_group_representative"]) else None
        it["in_core"] = it["core_set"] == "en"

    # links between a translated exercise and its English original (same exercise id, unique on both sides)
    by_xml = collections.defaultdict(list)
    for it in items:
        by_xml[(it["repo"], it["exercise_xml_id"])].append(it)
    for it in items:
        it["translation_of_item_id"] = None; it["translations"] = []
    mod_votes = collections.defaultdict(collections.Counter)
    for it in items:
        src = TRANSLATION_OF.get(it["repo"])
        if not src or len(by_xml[(it["repo"], it["exercise_xml_id"])]) != 1:
            continue
        m = by_xml.get((src, it["exercise_xml_id"]), [])
        if len(m) == 1 and m[0]["text_in_source"] == it["text_in_source"]:
            it["translation_of_item_id"] = m[0]["item_id"]
            m[0]["translations"].append({"language": it["language"], "item_id": it["item_id"]})
            mod_votes[(it["repo"], it["module_id"])][m[0]["module_id"]] += 1
    # objectives: where a translated section maps to one English section with the same number of objectives
    obj_by_mod = collections.defaultdict(list)
    for o in objectives:
        o["translation_of_objective_id"] = None
        obj_by_mod[(o["repo"], o["module_id"])].append(o)
    for (repo, mid), votes in mod_votes.items():
        (en_mid, n), = votes.most_common(1)
        if n < 0.8 * sum(votes.values()):
            continue
        tr_objs, en_objs = obj_by_mod.get((repo, mid), []), obj_by_mod.get((TRANSLATION_OF[repo], en_mid), [])
        if tr_objs and len(tr_objs) == len(en_objs):
            for x, y in zip(tr_objs, en_objs):
                x["translation_of_objective_id"] = y["objective_id"]

    # word-overlap baseline: TF-IDF cosine between the exercise and each candidate objective; word weights are
    # computed per publisher and language, so that adding a publisher does not move another publisher's scores
    obj_text = {o["objective_id"]: o["objective_text"] for o in objectives}
    obj_lead = {o["objective_id"]: o["objective_lead_in"] for o in objectives}
    obj_lang = {o["objective_id"]: (o["publisher"], o["language"]) for o in objectives}
    df = collections.defaultdict(collections.Counter); ndocs = collections.Counter()
    item_toks = {}
    for it in items:
        if it["text_in_source"]:
            t = tokens((it["instruction_text"] or "") + " " + it["problem_text"], it["language"])
            item_toks[it["item_id"]] = t
            df[(it["publisher"], it["language"])].update(set(t)); ndocs[(it["publisher"], it["language"])] += 1
    obj_toks = {}
    for o in objectives:
        t = tokens(o["objective_text"], o["language"]); obj_toks[o["objective_id"]] = t
        df[(o["publisher"], o["language"])].update(set(t)); ndocs[(o["publisher"], o["language"])] += 1
    idf = {lang: {t: math.log((1 + ndocs[lang]) / (1 + c)) + 1 for t, c in d.items()} for lang, d in df.items()}
    obj_vec = {oid: tfidf(t, idf[obj_lang[oid]]) for oid, t in obj_toks.items()}
    for it in items:
        it["lexical_scores"] = None; it["lexical_best_objective_id"] = None
        if it["item_id"] in item_toks and it["candidate_objective_ids"]:
            v = tfidf(item_toks[it["item_id"]], idf[(it["publisher"], it["language"])])
            sc = [round(cosine(v, obj_vec[oid]), 4) for oid in it["candidate_objective_ids"]]
            it["lexical_scores"] = sc
            if max(sc) > 0:
                it["lexical_best_objective_id"] = it["candidate_objective_ids"][sc.index(max(sc))]

    # sections: how many exercises and core exercises each holds
    n_core = collections.Counter()
    for it in items:
        if it["core_set"]:
            n_core[(it["repo"], it["module_id"])] += 1
    for s in sections:
        k = (s["repo"], s["module_id"])
        s["n_core_items"] = n_core[k]
        s["n_section_objectives"] = len(lo_by_mod.get(k, []))

    for t in key_terms:
        b = bk[t["book_slugs"][0]]
        t["language"] = b["language"]; t["discipline"] = b["discipline"]; t["subject"] = b["subject"]; t["license"] = b["license"]
        t["publisher"] = b["publisher"]
        ck = chapter_key(t["repo"], t["module_id"]); t["chapter_number"] = ck[2] if ck else None
    if key_terms:
        wgz(O / "key_terms.jsonl.gz", key_terms)

    wgz(O / "items.jsonl.gz", items); wgz(O / "objectives.jsonl.gz", objectives); wgz(O / "sections.jsonl.gz", sections)
    with open(O / "books.csv", "w", newline="", encoding="utf-8") as f:
        cols = ["slug", "title", "publisher", "language", "discipline", "subject", "license", "license_sources_disagree", "license_url",
                "repo_license_file", "repo", "source_commit", "source_commit_date", "source_url", "n_modules", "attribution"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(books)

    # annotation queue: core items, compact
    queue = []
    for it in items:
        if not it["in_core"]:
            continue
        leads = {obj_lead[oid] for oid in it["candidate_objective_ids"]}
        queue.append({"item_id": it["item_id"], "publisher": it["publisher"],
                      "book": bk[it["book_slugs"][0]]["title"], "subject": it["subject"],
                      "objectives_lead_in": leads.pop() if len(leads) == 1 else None,
                      "chapter_title": it["chapter_title"], "section_title": it["section_title"], "role": it["role"],
                      "group_titles": it["group_titles"], "instruction": it["instruction_text"],
                      "candidate_scope": it["candidate_scope"],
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
        "books_by_publisher": C(b["publisher"] for b in books),
        "sections_by_publisher": C(s["publisher"] for s in sections),
        "objectives_by_publisher": C(o["publisher"] for o in objectives),
        "objectives_en_not_duplicates": C(o["publisher"] for o in objectives if o["language"] == "en" and not o["duplicate_of_objective_id"]),
        "objectives_with_lead_in": sum(1 for o in objectives if o["objective_lead_in"]),
        "items_by_publisher": C(it["publisher"] for it in items),
        "core_items_by_publisher": C(it["publisher"] for it in core),
        "core_with_candidates_by_publisher": C(it["publisher"] for it in core if it["candidate_objective_ids"]),
        "core_by_publisher_and_discipline": {p: C(it["discipline"] for it in core if it["publisher"] == p) for p in sorted({b["publisher"] for b in books})},
        "core_by_subject": C(it["subject"] for it in core),
        "key_terms_by_publisher": C(t["publisher"] for t in key_terms),
        "items_duplicating_an_item_of_another_publisher": sum(1 for (l_, h_), g in groups.items() if len({x["publisher"] for x in g}) > 1 for x in g if not x["is_group_representative"]),
        "books_by_license": C(b["license"] for b in books),
        "books_license_sources_disagree": [b["slug"] for b in books if b["license_sources_disagree"]],
        "sections_total": len(sections), "objectives_total": len(objectives),
        "objectives_by_language": C(o["language"] for o in objectives),
        "objectives_en_by_verb_heuristic": C((o["bloom_verb_heuristic"] or "no_leading_verb") for o in objectives if o["language"] == "en"),
        "items_total": len(items), "items_by_language": C(it["language"] for it in items),
        "items_text_not_in_source": sum(1 for it in items if not it["text_in_source"]),
        "items_en_with_text": sum(1 for it in items if it["language"] == "en" and it["text_in_source"]),
        "core_items": len(core),
        "core_items_by_language": C(it["core_set"] for it in items if it["core_set"]),
        "core_items_with_candidate_objectives": sum(1 for it in core if it["candidate_objective_ids"]),
        "core_by_candidate_scope": C((it["candidate_scope"] or "none") for it in core),
        "objectives_by_source": C(o["objective_source"] for o in objectives),
        "objectives_by_scope": C(o.get("objective_scope") for o in objectives),
        "objectives_by_form": C(o["objective_form"] for o in objectives),
        "objectives_linked_to_english": sum(1 for o in objectives if o["translation_of_objective_id"]),
        "items_linked_to_english": C(it["language"] for it in items if it["translation_of_item_id"]),
        "items_linked_to_english_with_text": C(it["language"] for it in items if it["translation_of_item_id"] and it["text_in_source"]),
        "english_items_with_a_translation": sum(1 for it in items if it["translations"]),
        "core_with_lexical_best": sum(1 for it in core if it["lexical_best_objective_id"]),
        "core_with_two_or_more_candidates": sum(1 for it in core if len(it["candidate_objective_ids"]) >= 2),
        "core_by_instruction_kind": C((it.get("instruction_kind") or "none") for it in core),
        "key_terms_total": len(key_terms), "key_terms_by_language": C(t["language"] for t in key_terms),
        "sections_words_total": sum(s.get("n_words") or 0 for s in sections if pos[(s["repo"], s["module_id"])] is s),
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
