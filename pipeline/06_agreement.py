#!/usr/bin/env python3
"""Step 6. Agreement between two sets of labels (two models, two human coders, or model vs human).

Each input is a JSON Lines file with one row per item: {"item_id": ..., "bloom": ..., "knowledge": ...,
"format": ..., "alignment": ..., "objectives": [...]}  (the output of 04_annotate.py collect, or a coder
sheet converted with 05_gold_sample.py).

Reports, per field: n, raw agreement, Cohen's kappa; for bloom also quadratic-weighted kappa and the
share of pairs within one level; for objectives: exact-set match and mean Jaccard overlap.

Usage: python3 06_agreement.py A.jsonl B.jsonl [--out report.json]
"""
import argparse, collections, json

BLOOM = ["remember", "understand", "apply", "analyze", "evaluate", "create"]

def load(p):
    return {r["item_id"]: r for r in (json.loads(l) for l in open(p, encoding="utf-8") if l.strip())}

def kappa(pairs, weights=None, order=None):
    n = len(pairs)
    if n == 0:
        return None
    cats = order or sorted({x for p in pairs for x in p})
    idx = {c: i for i, c in enumerate(cats)}
    k = len(cats)
    O = [[0.0] * k for _ in range(k)]
    for a, b in pairs:
        O[idx[a]][idx[b]] += 1 / n
    ra = [sum(O[i]) for i in range(k)]; rb = [sum(O[i][j] for i in range(k)) for j in range(k)]
    def w(i, j):
        if weights == "quadratic" and k > 1:
            return ((i - j) ** 2) / ((k - 1) ** 2)
        return 0.0 if i == j else 1.0
    do = sum(w(i, j) * O[i][j] for i in range(k) for j in range(k))
    de = sum(w(i, j) * ra[i] * rb[j] for i in range(k) for j in range(k))
    return None if de == 0 else round(1 - do / de, 3)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--out")
    x = ap.parse_args()
    A, B = load(x.a), load(x.b)
    ids = sorted(set(A) & set(B))
    rep = {"n_common_items": len(ids)}
    for f in ("bloom", "knowledge", "format", "alignment"):
        pairs = [(A[i][f], B[i][f]) for i in ids if A[i].get(f) and B[i].get(f)]
        r = {"n": len(pairs), "raw_agreement": round(sum(a == b for a, b in pairs) / max(1, len(pairs)), 3),
             "cohen_kappa": kappa(pairs)}
        if f == "bloom":
            r["quadratic_weighted_kappa"] = kappa(pairs, "quadratic", BLOOM)
            r["within_one_level"] = round(sum(abs(BLOOM.index(a) - BLOOM.index(b)) <= 1 for a, b in pairs) / max(1, len(pairs)), 3)
            r["confusion"] = {f"{a}|{b}": c for (a, b), c in sorted(collections.Counter(pairs).items(), key=lambda t: -t[1]) if a != b}
            r["distribution_a"] = dict(collections.Counter(a for a, _ in pairs)); r["distribution_b"] = dict(collections.Counter(b for _, b in pairs))
        rep[f] = r
    sets = [(set(A[i].get("objectives") or []), set(B[i].get("objectives") or [])) for i in ids]
    rep["objectives"] = {"exact_set_match": round(sum(a == b for a, b in sets) / max(1, len(sets)), 3),
                         "mean_jaccard": round(sum((len(a & b) / len(a | b)) if (a | b) else 1.0 for a, b in sets) / max(1, len(sets)), 3)}
    s = json.dumps(rep, indent=1)
    print(s)
    if x.out:
        open(x.out, "w").write(s)

if __name__ == "__main__":
    main()
