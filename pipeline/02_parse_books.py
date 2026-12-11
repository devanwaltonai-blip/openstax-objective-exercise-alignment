#!/usr/bin/env python3
"""Step 2. Parse OpenStax CNXML sources into four linked tables (JSON Lines).

  books.jsonl       one row per book (collection)
  sections.jsonl    one row per book x module (chapter/section position in that book)
  objectives.jsonl  one row per stated learning objective (module level)
  items.jsonl       one row per exercise (worked examples, in-text checks, end-of-section practice, ...)
  key_terms.jsonl   one row per glossary entry (term and the book's own definition)

Standard library only. Read-only on the sources.

Usage: python3 02_parse_books.py --src /path/to/clones --manifest data/source_manifest.json --out data/parsed
"""
import argparse, hashlib, json, os, pathlib, re, sys
import xml.etree.ElementTree as ET

C = "{http://cnx.rice.edu/cnxml}"
MD = "{http://cnx.rice.edu/mdml}"
COL = "{http://cnx.rice.edu/collxml}"
M = "{http://www.w3.org/1998/Math/MathML}"

WS = re.compile(r"[ \t\r\f\v]+")
def clean(s):
    s = WS.sub(" ", s.replace(" ", " "))
    s = re.sub(r" *\n *", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()

def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""

# ---------- MathML -> compact linear text -------------------------------------------------
def math_text(e):
    t = local(e.tag)
    kids = list(e)
    def k(i):
        return math_text(kids[i]) if i < len(kids) else ""
    def wrap(s):
        s = s.strip()
        return s if re.fullmatch(r"[\w.Ͱ-Ͽ]+", s) else "(" + s + ")"
    if t in ("mi", "mn", "mo", "mtext", "ms"):
        return (e.text or "").strip()
    if t == "mfrac":
        return f"{wrap(k(0))}/{wrap(k(1))}"
    if t == "msup":
        return f"{wrap(k(0))}^{wrap(k(1))}"
    if t == "msub":
        return f"{wrap(k(0))}_{wrap(k(1))}"
    if t == "msubsup":
        return f"{wrap(k(0))}_{wrap(k(1))}^{wrap(k(2))}"
    if t == "msqrt":
        return "sqrt(" + " ".join(math_text(c) for c in kids) + ")"
    if t == "mroot":
        return f"root[{k(1)}]({k(0)})"
    if t in ("munder", "mover", "munderover"):
        base = k(0)
        rest = [math_text(c) for c in kids[1:]]
        if t == "mover" and rest and rest[0] in ("¯", "‾", "^", "→", "ˉ", "-", "―", "_"):
            return {"→": "vec", "^": "hat"}.get(rest[0], "bar") + "(" + base + ")"
        return base + "".join("[" + r + "]" for r in rest if r)
    if t == "mfenced":
        o, c_, sep = e.get("open", "("), e.get("close", ")"), (e.get("separators", ",") or ",")[0]
        return o + (sep + " ").join(math_text(c) for c in kids) + c_
    if t == "mtable":
        return "[" + "; ".join(math_text(c) for c in kids) + "]"
    if t in ("mtr", "mlabeledtr"):
        return ", ".join(math_text(c) for c in kids)
    if t in ("annotation", "annotation-xml"):
        return ""
    if t == "mspace":
        return " "
    # mrow, mtd, mstyle, math, semantics, menclose, mpadded, mphantom...
    out = (e.text or "").strip()
    out += " ".join(x for x in (math_text(c) for c in kids) if x != "")
    return out

# ---------- CNXML -> plain text ------------------------------------------------------------
BLOCK = {"para", "item", "title", "caption", "row", "equation", "note", "list", "table", "figure",
         "section", "problem", "solution", "commentary", "quote", "code", "media", "example", "exercise"}

def flatten(e, flags, skip_titles=False):
    """Plain-text rendering of an element. `flags` collects has_math/has_image/has_table/embed refs."""
    t = local(e.tag)
    if e.tag.startswith(M):
        flags["has_math"] = True
        return " " + math_text(e) + " " + (e.tail or "")
    if t == "image":
        return e.tail or ""
    if t == "media":
        flags["has_image"] = True
        alt = (e.get("alt") or "").strip()
        return f" [image: {alt}] " if alt else " [image] "
    if t == "link":
        url = e.get("url") or ""
        if url.startswith("#exercise/") or url.startswith("#ost/api/ex/"):
            flags.setdefault("embed_refs", []).append(url.split("/", 1)[1] if url.startswith("#exercise/") else url[len("#ost/api/ex/"):])
            return e.tail or ""
        inner = (e.text or "") + "".join(flatten(c, flags) for c in e)
        if not inner.strip() and e.get("target-id"):
            inner = "[ref]"
        return inner + (e.tail or "")
    if t == "newline":
        return "\n" + (e.tail or "")
    if t == "title" and skip_titles:
        return e.tail or ""
    if t == "table":
        flags["has_table"] = True
    parts = [e.text or ""]
    if t == "list":
        enumerated = e.get("list-type") == "enumerated"
        style = e.get("number-style", "arabic")
        n = 0
        for c in e:
            if local(c.tag) == "item":
                n += 1
                if enumerated:
                    lab = {"lower-alpha": chr(96 + n), "upper-alpha": chr(64 + n)}.get(style, str(n)) if n <= 26 else str(n)
                    parts.append(f"\n({lab}) " + flatten_children(c, flags).strip())
                else:
                    parts.append("\n- " + flatten_children(c, flags).strip())
            else:
                parts.append(flatten(c, flags))
        parts.append("\n")
    elif t == "row":
        cells = [clean(flatten_children(c, flags)) for c in e]
        parts.append(" | ".join(cells) + "\n")
    else:
        for c in e:
            parts.append(flatten(c, flags, skip_titles))
    s = "".join(parts)
    if t in BLOCK:
        s = "\n" + s + "\n"
    return s + (e.tail or "")

def flatten_children(e, flags):
    return (e.text or "") + "".join(flatten(c, flags) for c in e)

def text_of(e, flags=None, skip_titles=False):
    flags = {} if flags is None else flags
    s = flatten(e, flags, skip_titles)
    if e.tail:
        s = s[: len(s) - len(e.tail)]
    return clean(s)

# ---------- objectives ---------------------------------------------------------------------
STEM = re.compile(r"^(by the end of (this|the) (section|chapter|module|unit)|after (completing|studying|reading)|in this (section|chapter)|learning (objectives|outcomes)|al final de|po przeczytaniu|w tym (pod)?rozdziale|al finalizar)", re.I)

def objectives_from(container):
    """Objective strings from an abstract or a learning-objectives section."""
    out = []
    for lst in container.iter(C + "list"):
        for it in lst.findall(C + "item"):
            s = text_of(it)
            if s:
                out.append(s)
        if out:
            break
    if not out:
        for p in container.iter(C + "para"):
            s = text_of(p)
            if s and not STEM.match(s) and len(s) > 15:
                out.append(s)
    return out

OBJ_TITLE = re.compile(r"^\s*(section |chapter )?learning (objectives?|outcomes?)\s*:?\s*$", re.I)
TOPIC_LEAD = re.compile(r"you will learn about|you’ll learn about", re.I)
QTC = re.compile(r"^questions to consider\s*:?$", re.I)
INLINE_LO = re.compile(r"^learning objectives?\s*:\s*", re.I)
TITLE_VERBS = set("""analyze apply appraise assess calculate compare compute define demonstrate describe determine
differentiate discuss distinguish evaluate examine explain identify illustrate interpret journalize outline prepare
record summarize use understand""".split())
TITLE_AS_OBJECTIVE_REPOS = {"principles-accounting-bundle"}  # books whose section titles are their numbered objectives

def list_items(lst):
    return [t for t in (text_of(it) for it in lst.findall(C + "item")) if t]

def find_objectives(root, doc_class, title, repo_short):
    """Where and how a module states its objectives. Returns (strings, source, scope).

    Books state objectives in different places. The patterns are tried in a fixed order and the first that
    yields anything wins. `scope` is "chapter" when the statement sits in a chapter opener or is labelled as
    chapter objectives, otherwise "section".
    """
    opener = "introduction" in doc_class or doc_class == "intro"
    scope = "chapter" if opener else "section"
    ab = root.find(f".//{MD}abstract")
    if ab is not None:
        los = objectives_from(ab)
        if los:
            return los, "abstract", scope
    for sec in root.iter(C + "section"):
        cl = sec.get("class") or ""
        if "learning-objectives" in cl or "learning-outcomes" in cl:
            los = objectives_from(sec)
            if los:
                return los, "section", scope
    for note in root.iter(C + "note"):
        if "learning-objective" in (note.get("class") or ""):
            los = objectives_from(note)
            if los:
                return los, "note", scope
    for note in root.iter(C + "note"):
        if "chapter-objectives" in (note.get("class") or ""):
            lead = " ".join(text_of(p) for p in note.findall(C + "para"))
            if TOPIC_LEAD.search(lead):
                continue  # "In this chapter, you will learn about:" introduces a list of section titles, not objectives
            los = objectives_from(note)
            if los:
                return los, "chapter_note", "chapter"
    if "preface" not in doc_class:  # a preface describes the book's objectives feature; it states none
        for sec in root.iter(C + "section"):
            t = sec.find(C + "title")
            lst = sec.find(C + "list")
            if t is not None and lst is not None and OBJ_TITLE.match(text_of(t)):
                los = list_items(lst)
                if los:
                    return los, "titled_section", scope
    content = root.find(C + "content")
    kids = list(content) if content is not None else []
    for i, el in enumerate(kids[:6]):
        if local(el.tag) == "para" and QTC.match(text_of(el)) and i + 1 < len(kids) and local(kids[i + 1].tag) == "list":
            los = list_items(kids[i + 1])
            if los:
                return los, "questions_to_consider", scope
    if kids and local(kids[0].tag) == "list" and kids[0].get("list-type") == "enumerated":
        los = list_items(kids[0])
        if los and all(x.rstrip().endswith("?") for x in los):
            return los, "leading_question", scope
    for el in root.iter(C + "para"):
        if True:
            t = text_of(el)
            if INLINE_LO.match(t):
                body = INLINE_LO.sub("", t)
                parts = [x.strip(" ,;") for x in re.split(r",?\s*(?=Unit \d+\s?[A-Z]{1,2}\b)", body) if x.strip(" ,;")]
                los = [re.sub(r"^Unit \d+\s?[A-Z]{1,2}:?\s*", "", x) for x in parts]
                los = [x for x in los if len(x) > 15]
                if los:
                    return los, "inline_para", scope
    if repo_short in TITLE_AS_OBJECTIVE_REPOS and not opener and title:
        w = re.findall(r"[A-Za-z]+", title)
        if len(w) >= 4 and w[0].lower() in TITLE_VERBS:
            return [title], "section_title", "section"
    return [], None, None

# ---------- shared instructions ------------------------------------------------------------
NUMW = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
        "eleven": 11, "twelve": 12, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6}
NEXT_N = re.compile(r"\b(?:next|following|siguientes|próximos)\s+(\w+)\s+(?:exercises|questions|problems|items|ejercicios|preguntas|problemas)\b", re.I)
DIRECTIVE = re.compile(r"^(for (the|each|exercises|problems|questions|all)|in (the following|exercises|problems|each|questions)|"
                       r"use |using |solve|find |determine|evaluate|simplify|write|graph|answer|refer|given|identify|state |"
                       r"translate|perform|multiply|divide|add |subtract|factor|verify|decide|express|convert|calculate|compute|"
                       r"sketch|complete|consider|suppose|assume|match|choose|select|fill|classify|draw|show|prove|name |list |"
                       r"label|plot|construct|estimate|round|rewrite|expand|reduce|check|describe|explain|true or false|"
                       r"para |en los|en las|utilice|resuelva|halle|simplifique|clasifique|derive|calcule|encuentre|"
                       r"grafique|evalúe|escriba|dibuje|responda|indique|identifique|compruebe|demuestre|exprese|convierta|"
                       r"considere|suponga|w zadaniach|dla |w poniższych|oblicz|wyznacz|rozwiąż|znajdź|narysuj|określ|"
                       r"sprawdź|udowodnij|zapisz|skorzystaj)", re.I)
REFERS = re.compile(r"\b(following|next|siguientes|poniższ\w+) (\w+ )?(exercises?|questions?|problems?|ejercicios|preguntas|problemas|zada\w+)\b|\bexercises? \d", re.I)

def instruction_kind(s):
    """heading: a short label, not an instruction. directive: tells the student what to do in the exercises that
    follow. shared_context: data or a scenario that the following exercises draw on."""
    if len(s.split()) <= 6 and not re.search(r"[.:?!]\s*$", s):
        return "heading"
    if DIRECTIVE.match(s) or REFERS.search(s) or s.rstrip().endswith(":"):
        return "directive"
    return "shared_context"

def instruction_reach(s):
    """How many exercises an instruction says it covers ("answer the next three exercises"), or None."""
    m = NEXT_N.search(s)
    if not m:
        return None
    w = m.group(1).lower()
    return int(w) if w.isdigit() else NUMW.get(w)

# ---------- item role ----------------------------------------------------------------------
REVIEW_HINT = re.compile(r"review|chapter|practice-test|cumulative|test-prep|ap-test", re.I)
def item_role(anc, module_has_lo):
    tags = [a[0] for a in anc]
    classes = " ".join(a[1] for a in anc)
    if "example" in tags:
        return "worked_example"
    if "note" in tags:
        return "in_text_check"
    if "section" in tags and classes.strip():
        if not module_has_lo and REVIEW_HINT.search(classes):
            return "chapter_review"
        return "end_of_section_practice" if module_has_lo else "end_of_chapter_practice"
    return "in_text_check" if module_has_lo else "other"

def item_format(problem, ptext, flags):
    """Coarse, rule-based format guess (the annotation step refines this)."""
    for lst in problem.iter(C + "list"):
        if lst.get("list-type") == "enumerated" and lst.get("number-style", "") in ("lower-alpha", "upper-alpha"):
            n = len(lst.findall(C + "item"))
            if 2 <= n <= 6:
                return "multiple_choice", n
    low = ptext.lower()
    if re.search(r"\btrue or false\b|\btrue/false\b|¿verdadero o falso", low):
        return "true_false", None
    if "____" in ptext:
        return "fill_in_blank", None
    return "open_response", None

# ---------- main parse ---------------------------------------------------------------------
def parse_collection(path):
    root = ET.parse(path).getroot()
    def mdget(name):
        el = root.find(f".//{MD}{name}")
        return el
    title = (mdget("title").text or "").strip() if mdget("title") is not None else ""
    lang = (mdget("language").text or "").strip() if mdget("language") is not None else ""
    lic = mdget("license")
    slug = mdget("slug")
    uuid = mdget("uuid")
    book = {"title": title, "language": lang,
            "license_url": lic.get("url") if lic is not None else None,
            "license_name": (lic.text or "").strip() if lic is not None else None,
            "slug": (slug.text or "").strip() if slug is not None else pathlib.Path(path).name.replace(".collection.xml", ""),
            "book_uuid": (uuid.text or "").strip() if uuid is not None else None}
    rows = []
    chap = [0]
    def walk(node, trail, in_chapter):
        content = node.find(COL + "content")
        if content is None:
            return
        direct_modules = [c for c in content if c.tag == COL + "module"]
        subcols = [c for c in content if c.tag == COL + "subcollection"]
        is_chapter = bool(direct_modules) and node is not root
        ch_no = None
        if is_chapter:
            chap[0] += 1
            ch_no = chap[0]
        pos = 0
        for c in content:
            if c.tag == COL + "module":
                pos += 1
                rows.append({"module_id": c.get("document"), "unit_titles": trail[:-1] if is_chapter else trail,
                             "chapter_number": ch_no, "chapter_title": trail[-1] if is_chapter else None,
                             "position_in_chapter": pos if is_chapter else None})
            elif c.tag == COL + "subcollection":
                t = c.find(MD + "title")
                walk(c, trail + [(t.text or "").strip() if t is not None else ""], is_chapter)
    walk(root, [], False)
    return book, rows

def parse_module(path, repo_short):
    root = ET.parse(path).getroot()
    parent = {c: p for p in root.iter() for c in p}
    mid = path.parent.name
    title = root.find(C + "title")
    title = text_of(title) if title is not None else ""
    doc_class = root.get("class") or ""
    # objectives
    los, lo_src, lo_scope = find_objectives(root, doc_class, title, repo_short)
    objectives = [{"objective_id": f"{repo_short}:{mid}:LO{i+1}", "repo": repo_short, "module_id": mid,
                   "objective_index": i + 1, "objective_text": s, "objective_source": lo_src, "objective_scope": lo_scope}
                  for i, s in enumerate(los)]
    # exercises
    items = []
    for n, ex in enumerate(root.iter(C + "exercise"), 1):
        anc, p = [], parent.get(ex)
        titles = []
        while p is not None and p is not root:
            lt = local(p.tag)
            if lt in ("section", "note", "example"):
                anc.append((lt, p.get("class") or ""))
                tt = p.find(C + "title")
                if tt is not None and lt == "section":
                    titles.append(text_of(tt))
            p = parent.get(p)
        problem = ex.find(C + "problem")
        if problem is None:
            continue
        # shared instruction: nearest preceding sibling <para> ("For the following exercises, solve ...").
        # A short label is kept as a group title instead. An instruction that says how many exercises it
        # covers ("the next three exercises") stops applying after that many.
        instruction, instr_kind = None, None
        par = parent.get(ex)
        if par is not None:
            sibs = list(par)
            between = 0
            for sb in reversed(sibs[: sibs.index(ex)]):
                lt = local(sb.tag)
                if lt == "exercise":
                    between += 1
                    continue
                if lt == "para":
                    cand = text_of(sb, {}) or None
                    if cand:
                        kind = instruction_kind(cand)
                        reach = instruction_reach(cand)
                        if kind == "heading":
                            titles.insert(0, cand)
                        elif reach is not None and between >= reach:
                            pass
                        else:
                            instruction, instr_kind = cand, kind
                break
        pf = {}
        ptext = text_of(problem, pf, skip_titles=True)
        sols = ex.findall(C + "solution")
        sf = {}
        stext = "\n\n".join(text_of(s, sf, skip_titles=True) for s in sols) if sols else None
        comm = ex.find(C + "commentary")
        fmt, nopt = item_format(problem, ptext, pf)
        embed = pf.get("embed_refs")
        sec_classes = [a[1] for a in anc if a[0] == "section" and a[1]]
        note_classes = [a[1] for a in anc if a[0] == "note" and a[1]]
        items.append({
            "item_id": f"{repo_short}:{mid}:{ex.get('id') or 'ex' + str(n)}",
            "repo": repo_short, "module_id": mid, "exercise_xml_id": ex.get("id"),
            "order_in_module": n,
            "role": item_role(anc, bool(los)),
            "section_class": sec_classes[0] if sec_classes else None,
            "note_class": note_classes[0] if note_classes else None,
            "group_titles": list(reversed(titles)),
            "format_rule": fmt if not (embed and not ptext) else None, "n_options": nopt,
            "instruction_text": instruction, "instruction_kind": instr_kind,
            "problem_text": ptext if ptext else None,
            "solution_text": stext if stext else None,
            "commentary_text": text_of(comm, {}, skip_titles=True) if comm is not None else None,
            "has_solution": bool(stext),
            "has_math": bool(pf.get("has_math") or sf.get("has_math")),
            "has_image": bool(pf.get("has_image")), "has_table": bool(pf.get("has_table")),
            "embedded_exercise_refs": embed,
            "text_in_source": bool(ptext),
            "n_chars_problem": len(ptext),
            "problem_sha1": hashlib.sha1(re.sub(r"\W+", " ", ((instruction or "") + " || " + ptext).lower()).strip().encode()).hexdigest() if ptext else None,
        })
    # glossary
    terms = []
    for n, d in enumerate(root.iter(C + "definition"), 1):
        t, m = d.find(C + "term"), d.find(C + "meaning")
        if t is None or m is None:
            continue
        tt, mm = text_of(t), text_of(m)
        if tt and mm:
            terms.append({"term_id": f"{repo_short}:{mid}:T{n}", "repo": repo_short, "module_id": mid, "term": tt, "meaning": mm})
    # size of the section
    content = root.find(C + "content")
    body_words = len(text_of(content).split()) if content is not None else 0
    count = lambda tag: sum(1 for _ in root.iter(C + tag))
    meta = {"module_id": mid, "title": title, "doc_class": doc_class, "n_objectives": len(los),
            "objective_source": lo_src, "objective_scope": lo_scope,
            "n_words": body_words, "n_figures": count("figure"), "n_tables": count("table"), "n_examples": count("example"),
            "n_equations": count("equation"), "n_exercises": len(items), "n_key_terms": len(terms)}
    return meta, objectives, items, terms

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    manifest = {m["repo"].split("/")[-1]: m for m in json.load(open(a.manifest)) if m.get("status") == "ok"}
    fb = open(out / "books.jsonl", "w"); fs = open(out / "sections.jsonl", "w")
    fo = open(out / "objectives.jsonl", "w"); fi = open(out / "items.jsonl", "w"); ft = open(out / "key_terms.jsonl", "w")
    n = dict(books=0, sections=0, objectives=0, items=0, key_terms=0, parse_errors=0)
    for repo in sorted(manifest):
        rdir = pathlib.Path(a.src) / repo
        short = repo.replace("osbooks-", "")
        mods, mod_books = {}, {}
        for mp in sorted(rdir.glob("modules/*/index.cnxml")):
            try:
                meta, objs, items, terms = parse_module(mp, short)
            except ET.ParseError as e:
                n["parse_errors"] += 1
                print("parse error", mp, e, file=sys.stderr); continue
            mods[meta["module_id"]] = (meta, objs, items, terms)
        lic_first = manifest[repo].get("license_file_first_line")
        for cp in sorted(rdir.glob("collections/*.xml")):
            book, rows = parse_collection(cp)
            book.update({"repo": repo, "source_commit": manifest[repo]["commit"], "source_commit_date": manifest[repo]["commit_date"],
                         "source_url": manifest[repo]["source_url"], "repo_license_file": lic_first,
                         "n_modules": len(rows)})
            fb.write(json.dumps(book, ensure_ascii=False) + "\n"); n["books"] += 1
            for r in rows:
                meta = mods.get(r["module_id"], ({}, [], [], []))[0]
                r.update({"book_slug": book["slug"], "repo": short, "section_title": meta.get("title"),
                          "module_class": meta.get("doc_class"), "n_objectives": meta.get("n_objectives"),
                          "objective_source": meta.get("objective_source"), "objective_scope": meta.get("objective_scope"),
                          "n_words": meta.get("n_words"), "n_figures": meta.get("n_figures"), "n_tables": meta.get("n_tables"),
                          "n_examples": meta.get("n_examples"), "n_equations": meta.get("n_equations"),
                          "n_exercises": meta.get("n_exercises"), "n_key_terms": meta.get("n_key_terms"),
                          "language": book["language"]})
                fs.write(json.dumps(r, ensure_ascii=False) + "\n"); n["sections"] += 1
                mod_books.setdefault(r["module_id"], []).append(book["slug"])
        for mid, (meta, objs, items, terms) in mods.items():
            books = mod_books.get(mid, [])
            if not books:
                continue  # module not used by any book in this repo
            for o in objs:
                o["book_slugs"] = books
                fo.write(json.dumps(o, ensure_ascii=False) + "\n"); n["objectives"] += 1
            for it in items:
                it["book_slugs"] = books; it["section_title"] = meta["title"]
                it["n_objectives_in_section"] = meta["n_objectives"]
                fi.write(json.dumps(it, ensure_ascii=False) + "\n"); n["items"] += 1
            for t in terms:
                t["book_slugs"] = books; t["section_title"] = meta["title"]
                ft.write(json.dumps(t, ensure_ascii=False) + "\n"); n["key_terms"] += 1
    for f in (fb, fs, fo, fi, ft):
        f.close()
    print(json.dumps(n))

if __name__ == "__main__":
    main()
