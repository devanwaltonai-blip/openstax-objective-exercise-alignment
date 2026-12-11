#!/usr/bin/env python3
"""Step 5. Draw the human-coded validation ("gold") sample and make the coder sheets.

  sample    stratified random sample of core items and of English objectives; writes two blank
            coder sheets for each (same rows, different random order), a key file and id lists
  to-jsonl  convert a filled coder sheet (CSV) to the JSON Lines format 06_agreement.py reads

Sampling design: strata are disciplines. Allocation is proportional to the square root of the
stratum size, so mathematics (62% of the core set) does not crowd out the small disciplines.
Within a stratum, sections are drawn at random and one item is taken per section, so the sample
spreads over books and chapters. Each row carries a sampling weight (stratum size / stratum
sample) for population estimates. Items used to tune the codebook (the pilot) are excluded.

The first sample (600 exercises, 300 objectives) was drawn from the OpenStax books in version 0.2 and is kept as
it is. Books from a publisher added later get a supplementary sample of their own (--publisher with --prefix), so
that sheets already handed to coders stay valid.

Examples
  python3 05_gold_sample.py sample --data data/v0.2 --out gold --exclude runs/pilot-insession/requests.jsonl
  python3 05_gold_sample.py sample --data data/v0.3 --out gold --publisher "Saylor Academy" --prefix saylor_ --n-items 240 --n-objectives 120
  python3 05_gold_sample.py to-jsonl gold/coder_sheet_items_A.csv gold/items_A.jsonl --annotator "coder A"
"""
import argparse, collections, csv, gzip, json, math, pathlib, random, sys

BLOOM = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
KNOWLEDGE = ["factual", "conceptual", "procedural", "metacognitive"]
FORMAT = ["multiple_choice", "true_false", "fill_in_blank", "matching", "numeric_or_symbolic", "short_text",
          "extended_text", "graph_or_diagram", "proof_or_derivation", "code", "other"]
ALIGN = ["direct", "partial", "none", "no_objectives"]
FORM = ["behaviour", "question", "topic"]

def read_gz(p):
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return [json.loads(l) for l in f]

def allocate(sizes, n):
    """Square-root allocation, capped by stratum size, at least 2 per stratum where available."""
    w = {k: math.sqrt(v) for k, v in sizes.items()}
    tot = sum(w.values())
    alloc = {k: min(sizes[k], max(2, round(n * w[k] / tot))) for k in sizes}
    return alloc

def cmd_sample(a):
    rnd = random.Random(a.seed)
    D = pathlib.Path(a.data); O = pathlib.Path(a.out); O.mkdir(parents=True, exist_ok=True)
    disc = {}
    with open(D / "books.csv", newline="", encoding="utf-8") as f:
        for b in csv.DictReader(f):
            disc[b["subject"]] = b["discipline"]
    exclude = set()
    for p in a.exclude or []:
        for l in open(p, encoding="utf-8"):
            exclude.update(json.loads(l).get("item_ids", []))

    # ---- items
    pub = lambda r: (not a.publisher) or r.get("publisher", "OpenStax") == a.publisher
    X = a.prefix or ""
    queue = [q for q in read_gz(D / "annotation_queue.jsonl.gz") if q["item_id"] not in exclude and pub(q)]
    strata = collections.defaultdict(lambda: collections.defaultdict(list))   # discipline -> section -> items
    for q in queue:
        strata[disc.get(q["subject"], "other")][q["item_id"].rsplit(":", 1)[0]].append(q)
    sizes = {k: sum(len(v) for v in s.values()) for k, s in strata.items()}
    alloc = allocate(sizes, a.n_items)
    picked = []
    for k in sorted(strata):
        secs = sorted(strata[k]); rnd.shuffle(secs)
        take, rounds = [], 0
        while len(take) < alloc[k] and rounds < 50:      # one item per section per round
            for s in secs:
                pool = [q for q in strata[k][s] if q not in take]
                if pool and len(take) < alloc[k]:
                    take.append(rnd.choice(pool))
            rounds += 1
        for q in take:
            picked.append((k, sizes[k] / len(take), q))
    item_cols = ["row", "item_id", "book", "chapter", "section", "placement", "objectives_of_section", "shared_instruction",
                 "exercise", "solution_in_book", "bloom", "knowledge", "format", "objectives", "alignment",
                 "needs_missing_material", "coder_note"]
    def item_row(i, q):
        return [i, q["item_id"], q["book"], q.get("chapter_title") or "", q["section_title"], q["role"],
                ({"chapter": "(chapter objectives; the section lists none)\n", "chapter_sections": "(objectives of the chapter's sections)\n"}
                 .get(q.get("candidate_scope"), "") + (f"(introduced with: {q['objectives_lead_in']})\n" if q.get("objectives_lead_in") else "")
                 + "\n".join(f"{o['n']}. {o['text']}" for o in q["objectives"])) or "(none listed)",
                q.get("instruction") or "", q["problem"], q.get("solution") or "", "", "", "", "", "", "", ""]
    for coder in "AB":
        rows = [q for _, _, q in picked]; random.Random(f"{a.seed}-{coder}").shuffle(rows)
        with open(O / f"{X}coder_sheet_items_{coder}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(item_cols)
            for i, q in enumerate(rows, 1):
                w.writerow(item_row(i, q))
    with open(O / f"{X}gold_items_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["item_id", "stratum_discipline", "stratum_size", "sampling_weight"])
        for k, wt, q in picked:
            w.writerow([q["item_id"], k, sizes[k], round(wt, 3)])
    (O / f"{X}gold_item_ids.txt").write_text("\n".join(q["item_id"] for _, _, q in picked) + "\n")

    # ---- objectives
    objs = [o for o in read_gz(D / "objectives.jsonl.gz") if o["language"] == "en" and pub(o)]
    if a.publisher:   # supplementary samples skip copies of an objective found in other editions of a book
        objs = [o for o in objs if not o.get("duplicate_of_objective_id")]
    sec_title = {}
    for s in read_gz(D / "sections.jsonl.gz"):
        sec_title.setdefault((s["repo"], s["module_id"]), s["section_title"])
    ostr = collections.defaultdict(list)
    for o in objs:
        ostr[o["discipline"]].append(o)
    osizes = {k: len(v) for k, v in ostr.items()}
    oalloc = allocate(osizes, a.n_objectives)
    opicked = []
    for k in sorted(ostr):
        for o in rnd.sample(ostr[k], oalloc[k]):
            opicked.append((k, osizes[k] / oalloc[k], o))
    obj_cols = ["row", "objective_id", "book", "section", "introduced_with", "objective", "bloom", "knowledge", "measurable", "compound", "form", "coder_note"]
    for coder in "AB":
        rows = [o for _, _, o in opicked]; random.Random(f"{a.seed}-o{coder}").shuffle(rows)
        with open(O / f"{X}coder_sheet_objectives_{coder}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(obj_cols)
            for i, o in enumerate(rows, 1):
                w.writerow([i, o["objective_id"], o["book_slugs"][0], sec_title.get((o["repo"], o["module_id"]), ""),
                            o.get("objective_lead_in") or "", o["objective_text"], "", "", "", "", "", ""])
    with open(O / f"{X}gold_objectives_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["objective_id", "stratum_discipline", "stratum_size", "sampling_weight"])
        for k, wt, o in opicked:
            w.writerow([o["objective_id"], k, osizes[k], round(wt, 3)])
    (O / f"{X}gold_objective_ids.txt").write_text("\n".join(o["objective_id"] for _, _, o in opicked) + "\n")
    rep = {"seed": a.seed, "publisher": a.publisher or "all", "items_sampled": len(picked), "items_by_stratum": dict(collections.Counter(k for k, _, _ in picked)),
           "item_population_by_stratum": sizes, "items_excluded_as_pilot": len(exclude),
           "objectives_sampled": len(opicked), "objectives_by_stratum": dict(collections.Counter(k for k, _, _ in opicked)),
           "objective_population_by_stratum": osizes}
    (O / f"{X}sample_report.json").write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))

def truthy(v):
    v = v.strip().lower()
    if v in ("true", "t", "yes", "y", "1"): return True
    if v in ("false", "f", "no", "n", "0", ""): return False
    raise ValueError(f"not a yes/no value: {v!r}")

def cmd_to_jsonl(a):
    out, bad = [], []
    with open(a.sheet, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            try:
                if "item_id" in r:      # items sheet
                    if not r["bloom"].strip():
                        continue        # not coded yet
                    row = {"item_id": r["item_id"], "annotator": a.annotator, "bloom": r["bloom"].strip().lower(),
                           "knowledge": r["knowledge"].strip().lower(), "format": r["format"].strip().lower(),
                           "objectives": [int(x) for x in r["objectives"].replace(",", ";").split(";") if x.strip()],
                           "alignment": r["alignment"].strip().lower(),
                           "needs_missing_material": truthy(r["needs_missing_material"]), "note": r.get("coder_note", "")}
                    assert row["bloom"] in BLOOM and row["knowledge"] in KNOWLEDGE and row["format"] in FORMAT and row["alignment"] in ALIGN
                else:                   # objectives sheet
                    if not r["bloom"].strip():
                        continue
                    row = {"item_id": r["objective_id"], "unit": "objectives", "annotator": a.annotator,
                           "bloom": r["bloom"].strip().lower(), "knowledge": r["knowledge"].strip().lower(),
                           "measurable": truthy(r["measurable"]), "compound": truthy(r["compound"]),
                           "form": (r["form"].strip().lower() or "behaviour"), "note": r.get("coder_note", "")}
                    assert row["bloom"] in BLOOM and row["knowledge"] in KNOWLEDGE and row["form"] in FORM
                out.append(row)
            except Exception as e:
                bad.append((r.get("row"), repr(e)))
    with open(a.out, "w", encoding="utf-8") as f:
        for row in out:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(out)} rows written to {a.out}; {len(bad)} rows had values outside the codebook")
    for b in bad[:30]:
        print("  sheet row", b[0], b[1])

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sample"); p.add_argument("--data", required=True); p.add_argument("--out", required=True)
    p.add_argument("--n-items", type=int, default=600); p.add_argument("--n-objectives", type=int, default=300)
    p.add_argument("--exclude", nargs="*", help="requests.jsonl files whose items must not be sampled (pilot runs)")
    p.add_argument("--publisher", help="sample only this publisher's rows"); p.add_argument("--prefix", help="prefix for the output file names")
    p.add_argument("--seed", type=int, default=20261211); p.set_defaults(f=cmd_sample)
    p = sub.add_parser("to-jsonl"); p.add_argument("sheet"); p.add_argument("out"); p.add_argument("--annotator", required=True)
    p.set_defaults(f=cmd_to_jsonl)
    a = ap.parse_args(); a.f(a)

if __name__ == "__main__":
    main()
