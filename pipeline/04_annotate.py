#!/usr/bin/env python3
"""Step 4. Annotate exercises (and, as a second task, objectives) with cognitive level and related codes.

This is the step that spends API credits. It is written for the Anthropic API (Message Batches,
50% of standard prices, structured JSON output). Nothing is sent until you run `submit`.

  prepare  build the request file and print a cost estimate (no API call, no key needed)
  submit   send the requests as one or more batches (needs credentials; refuses above --max-usd)
  collect  wait for the batches, download, validate and write annotations.jsonl + real usage/cost

Two tasks (--task on prepare):
  items       one request = one textbook section with up to 8 of its exercises (codebook_prompt.md)
  objectives  one request = up to 40 learning objectives from one book (codebook_objectives_prompt.md)

Credentials are read by the SDK from your own machine: run `ant auth login` once, or set
ANTHROPIC_API_KEY in your shell. Never put a key in this file or in the data folder.

Examples
  python3 04_annotate.py prepare --queue data/v0.3/annotation_queue.jsonl.gz --run runs/pilot --sample 400
  python3 04_annotate.py submit  --run runs/pilot --max-usd 10
  python3 04_annotate.py collect --run runs/pilot
  python3 04_annotate.py prepare --task objectives --objectives data/v0.3/objectives.jsonl.gz --run runs/objectives
"""
import argparse, collections, csv, gzip, json, pathlib, random, sys, time

HERE = pathlib.Path(__file__).resolve().parent
# USD per million tokens (standard). Batches bill at 50%. Cached 2026-11-03: check current prices before a big run.
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}
BLOOM = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
SCHEMA = {
    "type": "object",
    "properties": {"exercises": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "n": {"type": "integer"},
            "bloom": {"type": "string", "enum": BLOOM},
            "knowledge": {"type": "string", "enum": ["factual", "conceptual", "procedural", "metacognitive"]},
            "format": {"type": "string", "enum": ["multiple_choice", "true_false", "fill_in_blank", "matching",
                       "numeric_or_symbolic", "short_text", "extended_text", "graph_or_diagram",
                       "proof_or_derivation", "code", "other"]},
            "objectives": {"type": "array", "items": {"type": "integer"}},
            "alignment": {"type": "string", "enum": ["direct", "partial", "none", "no_objectives"]},
            "needs_missing_material": {"type": "boolean"},
            "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
            "note": {"type": "string"},
        },
        "required": ["n", "bloom", "knowledge", "format", "objectives", "alignment",
                     "needs_missing_material", "confidence", "note"],
        "additionalProperties": False}}},
    "required": ["exercises"], "additionalProperties": False,
}

SCHEMA_OBJ = {
    "type": "object",
    "properties": {"objectives": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "n": {"type": "integer"},
            "bloom": {"type": "string", "enum": BLOOM},
            "knowledge": {"type": "string", "enum": ["factual", "conceptual", "procedural", "metacognitive"]},
            "measurable": {"type": "boolean"},
            "compound": {"type": "boolean"},
            "form": {"type": "string", "enum": ["behaviour", "question", "topic"]},
            "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
            "note": {"type": "string"},
        },
        "required": ["n", "bloom", "knowledge", "measurable", "compound", "form", "confidence", "note"],
        "additionalProperties": False}}},
    "required": ["objectives"], "additionalProperties": False,
}
TASKS = {
    "items": {"schema": SCHEMA, "key": "exercises", "codebook": "codebook_prompt.md", "out_tokens": 170, "max_tokens": 8000},
    "objectives": {"schema": SCHEMA_OBJ, "key": "objectives", "codebook": "codebook_objectives_prompt.md", "out_tokens": 110, "max_tokens": 16000},
}

def system_prompt(task="items"):
    return (HERE / TASKS[task]["codebook"]).read_text(encoding="utf-8")

def render(group):
    """User message for one request: one section, up to `per_request` exercises."""
    g0 = group[0]
    L = [f"Book: {g0['book']}", f"Chapter: {g0.get('chapter_title') or '(none)'}", f"Section: {g0['section_title']}", ""]
    if g0["objectives"]:
        L.append({"chapter": "Learning objectives of this chapter (the section lists none of its own):",
                  "chapter_sections": "Learning objectives of the sections of this chapter (this part lists none of its own):",
                  }.get(g0.get("candidate_scope"), "Learning objectives of this section:"))
        if g0.get("objectives_lead_in"):
            L.append(f"(The book introduces them with: \"{g0['objectives_lead_in'][:300]}\")")
        L += [f"{o['n']}. {o['text']}" for o in g0["objectives"]]
    else:
        L.append("Learning objectives of this section: (none listed)")
    L.append("")
    L.append("Exercises:")
    for i, q in enumerate(group, 1):
        L.append(f"--- Exercise {i} (placement: {q['role'].replace('_', ' ')}" +
                 (f"; group: {' > '.join(q['group_titles'])}" if q["group_titles"] else "") + ")")
        if q.get("instruction"):
            L.append(f"Shared instruction: {q['instruction'][:600]}")
        L.append(q["problem"][:2500])
        if q.get("solution"):
            L.append(f"[Solution given in the book: {q['solution'][:600]}]")
    return "\n".join(L)

def read_queue(path):
    op = gzip.open if str(path).endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return [json.loads(l) for l in f]

def build_item_requests(a):
    queue = read_queue(a.queue)
    if a.publisher:
        queue = [q for q in queue if q.get("publisher", "OpenStax") == a.publisher]
    if a.ids:
        keep = {l.strip() for l in open(a.ids) if l.strip()}
        queue = [q for q in queue if q["item_id"] in keep]
    by_sec = collections.defaultdict(list)
    for q in queue:
        by_sec[q["item_id"].rsplit(":", 1)[0]].append(q)
    secs = sorted(by_sec)
    if a.sample:  # sample whole sections, spread across subjects, until about --sample items
        rnd = random.Random(a.seed)
        by_subj = collections.defaultdict(list)
        for s in secs:
            by_subj[by_sec[s][0]["subject"]].append(s)
        for v in by_subj.values():
            rnd.shuffle(v)
        picked, n = [], 0
        while n < a.sample and any(by_subj.values()):
            for subj in sorted(by_subj):
                if by_subj[subj] and n < a.sample:
                    s = by_subj[subj].pop()
                    picked.append(s); n += min(len(by_sec[s]), a.max_per_section)
        secs = sorted(picked)
    reqs = []
    for s in secs:
        items = by_sec[s][: a.max_per_section] if a.sample else by_sec[s]
        for k in range(0, len(items), a.per_request):
            grp = items[k: k + a.per_request]
            reqs.append({"custom_id": f"r{len(reqs):06d}", "item_ids": [q["item_id"] for q in grp], "user": render(grp)})
    return reqs

def build_objective_requests(a):
    if not a.objectives:
        sys.exit("--task objectives needs --objectives data/<version>/objectives.jsonl.gz")
    d = pathlib.Path(a.objectives).parent
    objs = [o for o in read_queue(a.objectives) if o.get("language") == "en"]
    if a.publisher:
        objs = [o for o in objs if o.get("publisher", "OpenStax") == a.publisher]
    if not a.ids:   # copies of an objective in other editions take the label of the first copy
        objs = [o for o in objs if not o.get("duplicate_of_objective_id")]
    if a.ids:
        keep = {l.strip() for l in open(a.ids) if l.strip()}
        objs = [o for o in objs if o["objective_id"] in keep]
    if a.sample:
        rnd = random.Random(a.seed); rnd.shuffle(objs); objs = objs[: a.sample]
    sec = {}
    for s in read_queue(d / "sections.jsonl.gz"):
        sec.setdefault((s["repo"], s["module_id"]), s["section_title"])
    titles = {}
    with open(d / "books.csv", newline="", encoding="utf-8") as f:
        for b in csv.DictReader(f):
            titles[b["slug"]] = b["title"]
    by_book = collections.defaultdict(list)
    for o in sorted(objs, key=lambda o: (o["repo"], o["module_id"], o["objective_index"])):
        by_book[o["book_slugs"][0]].append(o)
    reqs = []
    for slug in sorted(by_book):
        L0 = [f"Book: {titles.get(slug, slug)} (subject: {by_book[slug][0]['subject']})", "", "Objectives:"]
        for k in range(0, len(by_book[slug]), a.per_request_objectives):
            grp = by_book[slug][k: k + a.per_request_objectives]
            L = L0 + [f"{i}. [Section: {sec.get((o['repo'], o['module_id']), '(unknown)')}] "
                      + (f"[Introduced with: {o['objective_lead_in'][:200]}] " if o.get("objective_lead_in") else "")
                      + o["objective_text"][:500] for i, o in enumerate(grp, 1)]
            reqs.append({"custom_id": f"r{len(reqs):06d}", "item_ids": [o["objective_id"] for o in grp], "user": "\n".join(L)})
    return reqs

def cmd_prepare(a):
    run = pathlib.Path(a.run); run.mkdir(parents=True, exist_ok=True)
    if a.task == "items" and not a.queue:
        sys.exit("--task items needs --queue data/<version>/annotation_queue.jsonl.gz")
    reqs = build_item_requests(a) if a.task == "items" else build_objective_requests(a)
    sysmsg = system_prompt(a.task)
    n_items = sum(len(r["item_ids"]) for r in reqs)
    in_chars = sum(len(r["user"]) + len(sysmsg) for r in reqs)
    with open(run / "requests.jsonl", "w", encoding="utf-8") as f:
        for r in reqs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (run / "system_prompt.txt").write_text(sysmsg, encoding="utf-8")
    pin, pout = PRICES.get(a.model, (None, None))
    est_in = in_chars / 3.3                      # rough: maths-heavy text runs short tokens
    per_item = a.out_tokens_per_item or TASKS[a.task]["out_tokens"]
    est_out = n_items * per_item                 # visible JSON + thinking at low effort (measure in the pilot)
    est = {"task": a.task, "model": a.model, "requests": len(reqs), "units": n_items, "est_input_tokens": int(est_in),
           "est_output_tokens": int(est_out)}
    if pin is not None:
        est["est_usd_batch"] = round((est_in * pin + est_out * pout) / 1e6 * 0.5, 2)
        est["est_usd_standard"] = round((est_in * pin + est_out * pout) / 1e6, 2)
    (run / "estimate.json").write_text(json.dumps(est, indent=1))
    (run / "config.json").write_text(json.dumps({"task": a.task, "model": a.model, "effort": a.effort}, indent=1))
    print(json.dumps(est, indent=1))

def cmd_submit(a):
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    run = pathlib.Path(a.run)
    cfg = json.loads((run / "config.json").read_text()); est = json.loads((run / "estimate.json").read_text())
    task = TASKS[cfg.get("task", "items")]
    if est.get("est_usd_batch") is None or est["est_usd_batch"] > a.max_usd:
        sys.exit(f"Estimated cost {est.get('est_usd_batch')} USD exceeds --max-usd {a.max_usd}. Nothing sent.")
    state_p = run / "state.json"
    if state_p.exists():
        sys.exit("This run was already submitted (state.json exists). Use `collect`, or prepare a new --run folder.")
    sysmsg = (run / "system_prompt.txt").read_text(encoding="utf-8")
    reqs = [json.loads(l) for l in open(run / "requests.jsonl", encoding="utf-8")]
    client = anthropic.Anthropic()
    batch_ids = []
    for k in range(0, len(reqs), a.batch_size):
        chunk = reqs[k: k + a.batch_size]
        batch = client.messages.batches.create(requests=[
            Request(custom_id=r["custom_id"], params=MessageCreateParamsNonStreaming(
                model=cfg["model"], max_tokens=task["max_tokens"],
                system=[{"type": "text", "text": sysmsg, "cache_control": {"type": "ephemeral"}}],
                output_config={"effort": cfg["effort"], "format": {"type": "json_schema", "schema": task["schema"]}},
                messages=[{"role": "user", "content": r["user"]}])) for r in chunk])
        batch_ids.append(batch.id)
        state_p.write_text(json.dumps({"batch_ids": batch_ids, "submitted_at": time.time()}, indent=1))
        print("submitted", batch.id, len(chunk), "requests")

def cmd_collect(a):
    import anthropic
    run = pathlib.Path(a.run)
    cfg = json.loads((run / "config.json").read_text()); state = json.loads((run / "state.json").read_text())
    task_name = cfg.get("task", "items"); key = TASKS[task_name]["key"]
    reqs = {json.loads(l)["custom_id"]: json.loads(l) for l in open(run / "requests.jsonl", encoding="utf-8")}
    client = anthropic.Anthropic()
    for bid in state["batch_ids"]:
        while True:
            b = client.messages.batches.retrieve(bid)
            if b.processing_status == "ended":
                break
            print(bid, b.processing_status, "processing:", b.request_counts.processing); time.sleep(60)
    usage = collections.Counter(); n_ok = n_bad = 0
    with open(run / "annotations.jsonl", "w", encoding="utf-8") as fo, open(run / "errors.jsonl", "w", encoding="utf-8") as fe:
        for bid in state["batch_ids"]:
            for res in client.messages.batches.results(bid):
                req = reqs.get(res.custom_id)
                if res.result.type != "succeeded":
                    fe.write(json.dumps({"custom_id": res.custom_id, "type": res.result.type, "item_ids": req and req["item_ids"]}) + "\n")
                    n_bad += len(req["item_ids"]) if req else 0; continue
                msg = res.result.message
                usage["input_tokens"] += msg.usage.input_tokens or 0
                usage["output_tokens"] += msg.usage.output_tokens or 0
                usage["cache_read_input_tokens"] += getattr(msg.usage, "cache_read_input_tokens", 0) or 0
                usage["cache_creation_input_tokens"] += getattr(msg.usage, "cache_creation_input_tokens", 0) or 0
                text = next((blk.text for blk in msg.content if blk.type == "text"), "")
                try:
                    if msg.stop_reason in ("refusal", "max_tokens"):
                        raise ValueError(msg.stop_reason)
                    rows = json.loads(text)[key]
                    by_n = {r["n"]: r for r in rows}
                    if sorted(by_n) != list(range(1, len(req["item_ids"]) + 1)):
                        raise ValueError("entry numbers do not match the request")
                except Exception as e:  # keep the raw text for inspection; these items get re-queued
                    fe.write(json.dumps({"custom_id": res.custom_id, "type": "bad_output", "why": str(e),
                                         "item_ids": req["item_ids"], "raw": text[:2000]}) + "\n")
                    n_bad += len(req["item_ids"]); continue
                for i, item_id in enumerate(req["item_ids"], 1):
                    r = by_n[i]; r.pop("n")
                    fo.write(json.dumps({"item_id": item_id, "unit": task_name, "annotator": cfg["model"], "effort": cfg["effort"],
                                         "run": run.name, **r}, ensure_ascii=False) + "\n"); n_ok += 1
    pin, pout = PRICES.get(cfg["model"], (0, 0))
    cost = (usage["input_tokens"] * pin + usage["output_tokens"] * pout) / 1e6 * 0.5  # cache tokens priced separately; see console for exact
    out = {"units_annotated": n_ok, "units_failed": n_bad, "usage": dict(usage), "approx_usd_batch": round(cost, 2)}
    (run / "usage.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
    if n_bad:
        ids = [i for l in open(run / "errors.jsonl") for i in (json.loads(l).get("item_ids") or [])]
        (run / "retry_ids.txt").write_text("\n".join(ids)); print("failed item ids written to retry_ids.txt (re-run prepare with --ids)")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare"); p.add_argument("--run", required=True)
    p.add_argument("--task", default="items", choices=sorted(TASKS))
    p.add_argument("--queue", help="items task: annotation_queue.jsonl.gz")
    p.add_argument("--objectives", help="objectives task: objectives.jsonl.gz (sections.jsonl.gz and books.csv are read from the same folder)")
    p.add_argument("--model", default="claude-opus-5-5", choices=sorted(PRICES)); p.add_argument("--effort", default="low")
    p.add_argument("--per-request", type=int, default=8); p.add_argument("--per-request-objectives", type=int, default=40)
    p.add_argument("--sample", type=int, default=0)
    p.add_argument("--max-per-section", type=int, default=8); p.add_argument("--seed", type=int, default=20261210)
    p.add_argument("--ids", help="file with item or objective ids to include (one per line)")
    p.add_argument("--publisher", help="only rows of this publisher, e.g. \"OpenStax\" or \"Saylor Academy\"")
    p.add_argument("--out-tokens-per-item", type=float, default=0, help="override the output-token assumption used in the estimate")
    p.set_defaults(f=cmd_prepare)
    p = sub.add_parser("submit"); p.add_argument("--run", required=True); p.add_argument("--max-usd", type=float, required=True)
    p.add_argument("--batch-size", type=int, default=5000); p.set_defaults(f=cmd_submit)
    p = sub.add_parser("collect"); p.add_argument("--run", required=True); p.set_defaults(f=cmd_collect)
    a = ap.parse_args(); a.f(a)

if __name__ == "__main__":
    main()
