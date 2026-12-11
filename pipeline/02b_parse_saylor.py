#!/usr/bin/env python3
"""Step 2b. Parse the Saylor Academy book archive (HTML, one page per section) into the same five tables
that 02_parse_books.py writes for OpenStax: books, sections, objectives, items, key_terms (JSON Lines).

Each book is a public repository `saylordotorg/text_*`. `index.html` holds the table of contents; each section
page `sNN-MM-*.html` holds the section's "Learning Objectives" block, its text, and its exercise blocks. The
markup is uniform across the archive:

  div.learning_objectives   the section's stated objectives (a list)
  div.exercises             an exercise block; its title says what kind ("Exercises", "Try It!", "Example 3", ...)
  div.qandaset              question-and-answer sets (mathematics and chemistry books), with a matching answers set
  div.callout               boxes; only a few titles hold exercises ("Checking Your Understanding", ...)
  span.margin_term          a key term with the book's own definition

Needs lxml. Read-only on the sources.

Usage: python3 02b_parse_saylor.py --src /path/to/saylor-clones --manifest data/source_manifest_saylor.json --out data/parsed_saylor
"""
import argparse, hashlib, importlib.util, json, os, pathlib, re, sys
from lxml import html as LH

_spec = importlib.util.spec_from_file_location("parse_books", pathlib.Path(__file__).with_name("02_parse_books.py"))
PB = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PB)
clean, math_text, instruction_kind = PB.clean, PB.math_text, PB.instruction_kind

PUBLISHER = "Saylor Academy"
LICENSE = "CC-BY-NC-SA-3.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-nc-sa/3.0/"

BLOCK_TAGS = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table", "ol", "ul", "blockquote", "pre", "dl", "dt", "dd"}

def cls(e):
    return e.get("class") or ""

def flatten(e, flags):
    """Plain-text rendering of an HTML element (same conventions as the OpenStax parser)."""
    if not isinstance(e.tag, str):
        return e.tail or ""
    t, c = e.tag, cls(e)
    tail = e.tail or ""
    if t == "math":
        flags["has_math"] = True
        return " " + math_text(e) + " " + tail
    if t in ("script", "style"):
        return tail
    if t == "img":
        flags["has_image"] = True
        alt = (e.get("alt") or "").strip()
        return (f" [image: {alt}] " if alt else " [image] ") + tail
    if t == "br":
        return "\n" + tail
    if t == "span" and ("footnote" in c or "glossdef" in c):
        return tail
    if t in ("h3", "h2", "h4") and "title" in c and flags.get("skip_titles"):
        return tail
    if t == "table":
        flags["has_table"] = True
    parts = [e.text or ""]
    if t in ("ol", "ul"):
        num = e.get("numeration") or ""
        n = 0
        for k in e:
            if isinstance(k.tag, str) and k.tag == "li":
                n += 1
                body = ((k.text or "") + "".join(flatten(x, flags) for x in k)).strip()
                if t == "ol":
                    lab = {"loweralpha": chr(96 + n), "upperalpha": chr(64 + n)}.get(num, str(n)) if n <= 26 else str(n)
                    parts.append(f"\n({lab}) " + body)
                else:
                    parts.append("\n- " + body)
            else:
                parts.append(flatten(k, flags))
        parts.append("\n")
    elif t == "tr":
        cells = [clean((k.text or "") + "".join(flatten(x, flags) for x in k)) for k in e if isinstance(k.tag, str)]
        parts.append(" | ".join(cells) + "\n")
    elif t in ("sup", "sub"):
        inner = (e.text or "") + "".join(flatten(k, flags) for k in e)
        mark = "^" if t == "sup" else "_"
        return (mark + inner if inner.strip() else inner) + tail
    else:
        for k in e:
            parts.append(flatten(k, flags))
    s = "".join(parts)
    if t in BLOCK_TAGS:
        s = "\n" + s + "\n"
    return s + tail

def text_of(e, flags=None, skip_titles=False):
    flags = {} if flags is None else flags
    if skip_titles:
        flags["skip_titles"] = True
    s = flatten(e, flags)
    if e.tail:
        s = s[: len(s) - len(e.tail)]
    flags.pop("skip_titles", None)
    return clean(s)

def text_many(els, flags=None):
    flags = {} if flags is None else flags
    return clean("\n".join(text_of(x, flags, skip_titles=True) for x in els))

def kids(e):
    return [k for k in e if isinstance(k.tag, str)]

def title_of(block):
    h = block.find("./h3")
    if h is None:
        h = block.find("./h2")
    return re.sub(r"\s+", " ", h.text_content()).strip() if h is not None else ""

# ---------- which blocks hold what ---------------------------------------------------------
ANSWER_TITLE = re.compile(r"^(self-test answers?|answers?\b.*|answer key|solutions?\b.*|.*\banswers$)", re.I)
EXAMPLE_TITLE = re.compile(r"^(examples?|sample problem|worked example)\b", re.I)
CALLOUT_EXERCISE = re.compile(r"^(checking your understanding|opening case exercises|review questions?|discussion questions?|"
                              r"exercises?|questions?|problems?|self-check|test yourself)\s*$", re.I)
IN_TEXT = re.compile(r"^(try it|checking your understanding|test yourself|exercise \d|review problem|stop and think|"
                     r"skill-building|concept review|your process|checkpoint|opening case)", re.I)
SINGULAR = re.compile(r"^(exercise|problem|review problem|comprehensive problem|case question|ethical dilemma|geography exercise|"
                      r"discussion starter|checkpoint exercise|group exercise|individual exercise|journal entry|try it|"
                      r"skill builder)\b", re.I)
MARKER = re.compile(r"^(solutions?( to .*)?|given|asked for|strategy|test yourself|exercise|skill-building exercise|answers?)\s*:?\s*$", re.I)
MARK_INLINE = re.compile(r"^(solution|given|asked for|strategy|answers?)\s*:\s*\S", re.I)
EOC_REVIEW = re.compile(r"review", re.I)
EOC_BLOCK = re.compile(r"end-of-chapter|chapter (review|exercises|skills test|case|assessment)|sample exam|comprehensive", re.I)
EOC_TITLE = re.compile(r"end-of-chapter|chapter (exercises|activities|assignments|summary|assessment|case)|summary and exercises|"
                       r"^exercises$|^cases?( and problems)?$|^case studies$|discussion questions and activities|review", re.I)
# Element ids in the source start with a book-specific token that can carry a creator's name. The books ask not
# to be attributed to their original creators, so ids are stored from the chapter part onward.
ID_TAIL = re.compile(r"^(?:.*?[-_.])??((?:ch|app|pref|fm|bm)\d+[a-z]?(?:[-_].*)?)$")

def neutral_id(x):
    m = ID_TAIL.match(x)
    return m.group(1) if m else "x" + hashlib.sha1(x.encode("utf-8")).hexdigest()[:10]

NOISE = re.compile(r"^(please be sure you are familiar with|problems marked with)", re.I)
LEAD = re.compile(r"^(after (studying|reading|completing)|by the end of|upon complet|at the end of|in this (section|chapter)|"
                  r"reading this chapter|when you (have )?(finish|complet)|you should be able).{0,120}:?\s*$", re.I)

def marker_of(el):
    """The marker word if this paragraph is only a label such as "Solution:" or "Test Yourself"."""
    if el.tag not in ("p", "h4", "h5"):
        return None
    s = re.sub(r"\s+", " ", el.text_content()).strip()
    if MARKER.match(s):
        return re.sub(r"[\s:]+$", "", s).lower()
    return None

def li_items(lst):
    return [k for k in lst if isinstance(k.tag, str) and k.tag == "li"]

def item_format(li_or_els, ptext, block_title):
    """Coarse, rule-based format guess, as for OpenStax: a short lettered list of 2-6 entries reads as options,
    unless most entries are themselves questions or the stem before the list is a finished sentence (then the
    letters are parts of one open question)."""
    els = li_or_els if isinstance(li_or_els, list) else [li_or_els]
    for el in els:
        for lst in el.iter("ol"):
            ents = [re.sub(r"\s+", " ", x.text_content()).strip() for x in li_items(lst)]
            if (lst.get("numeration") or "") in ("loweralpha", "upperalpha") and 2 <= len(ents) <= 6:
                stem = ptext.split("\n(a) ")[0].strip()
                if sum(1 for x in ents if x.endswith("?")) >= len(ents) / 2 or stem.endswith((".", "!", ")")) or not stem:
                    return "open_response", None   # lettered parts of one open question
                return "multiple_choice", len(ents)
    low = ptext.lower()
    if re.search(r"\btrue or false\b|\btrue/false\b", low) or re.match(r"true or false", block_title, re.I):
        return "true_false", None
    if "____" in ptext:
        return "fill_in_blank", None
    return "open_response", None

def sha(instruction, ptext):
    return hashlib.sha1(re.sub(r"\W+", " ", ((instruction or "") + " || " + ptext).lower()).strip().encode()).hexdigest()

class Page:
    """One section page."""
    def __init__(self, path, repo_short, mid, is_opener):
        self.repo_short, self.mid, self.is_opener = repo_short, mid, is_opener
        root = LH.parse(str(path)).getroot()
        bc = root.get_element_by_id("book-content", None)
        self.bc = bc if bc is not None else root
        h = self.bc.find(".//h2")
        if h is None:
            h = self.bc.find(".//h1")
        t = ""
        if h is not None:
            for sp in h.findall("./span[@class='title-prefix']"):
                sp.drop_tree()
            t = re.sub(r"\s+", " ", h.text_content()).strip()
        self.title = t
        self.items, self.objectives, self.terms = [], [], []
        self.unmatched_answers = 0
        self.n = 0

    # ----- objectives
    def parse_objectives(self):
        los, src = [], None
        for b in self.bc.iter("div"):
            if cls(b).split(" ")[0] != "learning_objectives":
                continue
            title = title_of(b)
            this = []
            lead = None
            first = next((k for k in kids(b) if k.tag not in ("h3", "h2")), None)
            if first is not None and first.tag == "p" and b.find(".//ol") is not None or (first is not None and first.tag == "p" and b.find(".//ul") is not None):
                lead = text_of(first) or None
            for lst in b.iter("ol", "ul"):
                if lst.getparent() is not None and lst.getparent().tag == "li":
                    continue  # nested list: part of its parent entry
                for li in li_items(lst):
                    s = text_of(li)
                    if s:
                        this.append(s)
            if not this:
                for p in b.iter("p"):
                    s = text_of(p)
                    if s and len(s) > 15 and not LEAD.match(s):
                        this.append(s)
            if this:
                kind = "topics_block" if re.match(r"topics?\s*$", title, re.I) else "learning_objectives_block"
                src = src or kind
                los += [(s, kind, lead) for s in this]
        scope = "chapter" if self.is_opener else "section"
        self.objectives = [{"objective_id": f"{self.repo_short}:{self.mid}:LO{i+1}", "repo": self.repo_short, "module_id": self.mid,
                            "objective_index": i + 1, "objective_text": s, "objective_lead_in": lead,
                            "objective_source": kind, "objective_scope": scope}
                           for i, (s, kind, lead) in enumerate(los)]
        self.lo_source, self.lo_scope = src, (scope if los else None)

    # ----- items
    def role(self, block_title, example=False):
        if example:
            return "worked_example"
        if IN_TEXT.match(block_title):
            return "in_text_check"
        if EOC_TITLE.search(self.title) or EOC_BLOCK.search(block_title):
            return "chapter_review" if EOC_REVIEW.search(self.title + " " + block_title) and not self.objectives else "end_of_chapter_practice"
        if self.objectives and not self.is_opener:
            return "end_of_section_practice"
        return "other"

    def add(self, xml_id, block_class, titles, instruction, ptext, pflags, stext=None, sflags=None, role=None, fmt=(None, None)):
        ptext = ptext or ""
        if not ptext.strip():
            return None
        self.n += 1
        sflags = sflags or {}
        ik = instruction_kind(instruction) if instruction else None
        if ik == "heading":  # a short label, not an instruction: keep it as a group title
            titles = titles + [instruction]; instruction = None; ik = None
        xml_id = neutral_id(xml_id)
        while xml_id in self.used_ids:   # two source ids that differ only in the dropped token
            xml_id += "+"
        self.used_ids.add(xml_id)
        it = {"item_id": f"{self.repo_short}:{self.mid}:{xml_id}", "repo": self.repo_short, "module_id": self.mid,
              "exercise_xml_id": xml_id, "order_in_module": self.n, "role": role,
              "section_class": block_class, "note_class": None, "group_titles": [t for t in titles if t],
              "format_rule": fmt[0], "n_options": fmt[1],
              "instruction_text": instruction or None, "instruction_kind": ik,
              "problem_text": ptext, "solution_text": stext or None, "commentary_text": None,
              "has_solution": bool(stext), "has_math": bool(pflags.get("has_math") or sflags.get("has_math")),
              "has_image": bool(pflags.get("has_image")), "has_table": bool(pflags.get("has_table")),
              "embedded_exercise_refs": None, "text_in_source": True, "n_chars_problem": len(ptext),
              "problem_sha1": sha(instruction, ptext)}
        self.items.append(it)
        return it

    def segmented(self, block, bid, title, block_class):
        """A block that carries its own solution: split it at label paragraphs ("Solution", "Test Yourself", "Answer")."""
        segs, cur = [("problem", [])], "problem"
        for el in kids(block):
            if el.tag in ("h3", "h2"):
                continue
            m = marker_of(el)
            if m:
                m = "solution" if m.startswith("solution") else m
                segs.append((m, [])); continue
            segs[-1][1].append(el)
        # inline "Answer: ..." / "Solution: ..." paragraphs start a new segment too
        out = []
        past_cut = [False]
        for name, els in segs:
            if name in ("test yourself", "exercise", "skill-building exercise"):
                past_cut[0] = True
            cur_els = []
            for el in els:
                s = re.sub(r"\s+", " ", el.text_content()).strip()
                mi = MARK_INLINE.match(s) if el.tag == "p" else None
                if mi:
                    out.append((name, cur_els))
                    name, cur_els = ("answer" if mi.group(1).lower().startswith("answer") else mi.group(1).lower()), [el]
                    if name == "answer" and past_cut[0]:
                        out.append((name, cur_els)); name, cur_els = "exercise", []   # an inline answer is one paragraph
                else:
                    cur_els.append(el)
            out.append((name, cur_els))
        segs = [(n_, e_) for n_, e_ in out if e_ or n_ in ("test yourself", "exercise", "skill-building exercise")]
        names = [n_ for n_, _ in segs]
        if "solution" not in names and "answer" not in names and "answers" not in names:
            return False
        example = bool(EXAMPLE_TITLE.match(title))
        # part 1: everything up to the follow-up exercise
        cut = next((i for i, n_ in enumerate(names) if n_ in ("test yourself", "exercise", "skill-building exercise")), len(segs))
        first, rest = segs[:cut], segs[cut:]
        def split(parts, sol_names):
            p_els, s_els, seen = [], [], False
            for n_, e_ in parts:
                if n_ in sol_names:
                    seen = True
                (s_els if seen else p_els).extend(e_)
            return p_els, s_els
        p_els, s_els = split(first, ("given", "asked for", "strategy", "solution", "answer", "answers"))
        pf, sf = {}, {}
        ptext, stext = text_many(p_els, pf), text_many(s_els, sf)
        if ptext and stext:
            self.add(bid, block_class, [title], None, ptext, pf, stext, sf, role=self.role(title, example),
                     fmt=item_format(p_els, ptext, title))
        if rest:
            label = "Test Yourself" if names[cut] == "test yourself" else "Exercise"
            pairs, cur_q, cur_a = [], [], []
            for n_, e_ in rest:
                if n_ in ("answer", "answers", "solution"):
                    cur_a.extend(e_)
                else:
                    if cur_a:   # a new question after an answer: the block holds more than one follow-up exercise
                        pairs.append((cur_q, cur_a)); cur_q, cur_a = [], []
                    cur_q.extend(e_)
            pairs.append((cur_q, cur_a))
            for j, (p_els, s_els) in enumerate(pairs, 1):
                pf, sf = {}, {}
                ptext, stext = text_many(p_els, pf), text_many(s_els, sf)
                stext = re.sub(r"^answers?\s*:\s*", "", stext, flags=re.I) if stext else stext
                if ptext:
                    self.add(bid + "-check" + (str(j) if j > 1 else ""), block_class, [title, label], None,
                             ptext, pf, stext, sf, role="in_text_check", fmt=item_format(p_els, ptext, title))
        return True

    def exercise_block(self, block, block_class):
        title = title_of(block)
        bid = block.get("id") or f"b{self.n + 1}"
        if ANSWER_TITLE.match(title) and "answers are below" not in title.lower():
            self.answer_block(block)
            return
        if block_class == "callout":
            if EXAMPLE_TITLE.match(title):
                self.segmented(block, bid, title, block_class)   # only kept when it has a solution
                return
            if not CALLOUT_EXERCISE.match(title):
                return
        start = len(self.items)
        if self.segmented(block, bid, title, block_class):
            self.last_block = self.items[start:]
            return
        if EXAMPLE_TITLE.match(title):
            return  # an example with no marked solution is illustration, not an exercise
        body = [k for k in kids(block) if k.tag not in ("h3", "h2")]
        lists = [k for k in body if k.tag == "ol"]
        has_context = any(k.tag != "ol" and k.text_content().strip() for k in body)
        single = (not lists) or (SINGULAR.match(title) and not re.search(r"s\W*$", title) and has_context)
        role = self.role(title)
        if single:
            pf = {}
            ptext = text_many(body, pf)
            self.add(bid, block_class, [title], None, ptext, pf, role=role, fmt=item_format(body, ptext, title))
        else:
            context, q = [], 0
            for k in body:
                if k.tag == "ol":
                    instruction = text_many(context) if context else None
                    for li in li_items(k):
                        q += 1
                        pf = {}
                        ptext = text_of(li, pf)
                        self.add(f"{bid}-q{q}", block_class, [title], instruction, ptext, pf, role=role,
                                 fmt=item_format(li, ptext, title))
                    context = []
                elif (k.text_content().strip() or k.find(".//img") is not None) and not NOISE.match(k.text_content().strip()):
                    context.append(k)
        self.last_block = self.items[start:]

    def answer_block(self, block):
        prev = getattr(self, "last_block", [])
        body = [k for k in kids(block) if k.tag not in ("h3", "h2")]
        lists = [k for k in body if k.tag == "ol"]
        ok = False
        if prev and len(lists) == 1 and len(body) == 1:
            ans = li_items(lists[0])
            if len(ans) == len(prev):
                for it, a in zip(prev, ans):
                    sf = {}
                    s = text_of(a, sf)
                    if s and not it["solution_text"]:
                        it["solution_text"], it["has_solution"] = s, True
                        it["has_math"] = it["has_math"] or bool(sf.get("has_math"))
                ok = True
        elif len(prev) == 1 and not lists:
            sf = {}
            s = text_many(body, sf)
            if s and not prev[0]["solution_text"]:
                prev[0]["solution_text"], prev[0]["has_solution"] = s, True
            ok = bool(s)
        if not ok:
            self.unmatched_answers += 1
        self.last_block = []

    def qandaset(self, block):
        title = title_of(block)
        if re.match(r"answers?\s*$", title, re.I):
            for ent in block.iter("li"):
                if "qandaentry" not in cls(ent):
                    continue
                a = ent.find(".//div[@class='answer']")
                qid = (ent.get("id") or "")
                qid = qid[:-4] if qid.endswith("_ans") else qid
                it = self.by_qid.get(qid)
                if a is not None and it is not None:
                    sf = {}
                    s = text_of(a, sf)
                    if s and not it["solution_text"]:
                        it["solution_text"], it["has_solution"] = s, True
                        it["has_math"] = it["has_math"] or bool(sf.get("has_math"))
            return
        role = self.role(title)
        def walk(node, titles, instruction):
            for k in kids(node):
                c = cls(k)
                if k.tag in ("h3", "h4") and "title" in c:
                    if node is not block:
                        titles = titles[:1] + [re.sub(r"\s+", " ", k.text_content()).strip()]
                    instruction = None
                elif k.tag == "p":
                    s = text_of(k)
                    if s and NOISE.match(s):
                        continue
                    instruction = s or instruction
                elif k.tag == "li" and "qandaentry" in c:
                    q = k.find("./div[@class='question']")
                    if q is None:
                        continue
                    pf = {}
                    ptext = text_of(q, pf)
                    qid = k.get("id") or f"qa{self.n + 1}"
                    a = k.find("./div[@class='answer']")
                    sf = {}
                    stext = text_of(a, sf) if a is not None else None
                    it = self.add(qid, "qandaset", list(titles), instruction, ptext, pf, stext, sf, role=role,
                                  fmt=item_format(q, ptext, title))
                    if it:
                        self.by_qid[qid] = it
                elif k.tag in ("ol", "div", "ul"):
                    walk(k, titles, instruction if k.tag != "ol" or "qandadiv" not in c else None)
        walk(block, [title], None)

    def parse_items(self):
        self.by_qid, self.last_block, self.used_ids = {}, [], set()
        for b in self.bc.iter("div"):
            c0 = cls(b).split(" ")[0]
            if c0 == "exercises":
                self.exercise_block(b, "exercises")
            elif c0 == "callout":
                self.exercise_block(b, "callout")
            elif c0 == "qandaset":
                self.qandaset(b)

    def parse_terms(self):
        seen = set()
        for sp in self.bc.iter("span"):
            if "margin_term" not in cls(sp):
                continue
            t = sp.find(".//a[@class='glossterm']")
            d = sp.find(".//span[@class='glossdef']")
            if t is None or d is None:
                continue
            tt = re.sub(r"\s+", " ", t.text_content()).strip()
            dflags = {}
            mm = clean((d.text or "") + "".join(flatten(x, dflags) for x in d))
            if tt and mm and tt.lower() not in seen:
                seen.add(tt.lower())
                self.terms.append({"term_id": f"{self.repo_short}:{self.mid}:T{len(self.terms)+1}", "repo": self.repo_short,
                                   "module_id": self.mid, "term": tt, "meaning": mm})

    def meta(self):
        def count(pred):
            return sum(1 for d in self.bc.iter("div", "span") if pred(cls(d).split(" ")[0], d))
        words = len(text_of(self.bc).split())
        return {"module_id": self.mid, "title": self.title, "n_objectives": len(self.objectives),
                "objective_source": self.lo_source, "objective_scope": self.lo_scope, "n_words": words,
                "n_figures": count(lambda c, d: c in ("figure", "informalfigure")),
                "n_tables": count(lambda c, d: c in ("table", "informaltable")),
                "n_examples": sum(1 for it in self.items if it["role"] == "worked_example"),
                "n_equations": count(lambda c, d: c in ("equation", "informalequation")),
                "n_exercises": len(self.items), "n_key_terms": len(self.terms)}

def parse_toc(index_path):
    root = LH.parse(str(index_path)).getroot()
    bc = root.get_element_by_id("book-content", None)
    h1 = bc.find(".//h1") if bc is not None else None
    title = re.sub(r"\s+", " ", h1.text_content()).strip() if h1 is not None else ""
    ed = root.get_element_by_id("edition", None)
    edition = re.sub(r"\s+", " ", ed.text_content()).strip() if ed is not None else ""
    top = root.get_element_by_id("toc-top-ul", None)
    rows = []
    if top is None:
        return title, edition, rows
    for li in top.findall("./li"):
        a = li.find("./h3/a")
        if a is None:
            continue
        ctitle = re.sub(r"\s+", " ", a.text_content()).strip()
        m = re.match(r"Chapter (\d+)\s*[:.]?\s*(.*)$", ctitle)
        ch_no, ch_title = (int(m.group(1)), m.group(2)) if m else (None, ctitle)
        subs = li.findall("./ul/li/a")
        if subs:
            for pos, s in enumerate(subs, 1):
                rows.append({"file": s.get("href"), "chapter_number": ch_no, "chapter_title": ch_title if m else None,
                             "position_in_chapter": pos if m else None, "toc_title": re.sub(r"\s+", " ", s.text_content()).strip(),
                             "front_or_back": None if m else ctitle})
        else:
            rows.append({"file": a.get("href"), "chapter_number": ch_no, "chapter_title": ch_title if m else None,
                         "position_in_chapter": 1 if m else None, "toc_title": ctitle, "front_or_back": None if m else ctitle})
    return title, edition, rows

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
    n = dict(books=0, sections=0, objectives=0, items=0, key_terms=0, parse_errors=0, missing_pages=0, unmatched_answer_blocks=0,
             books_skipped_no_objectives_or_exercises=[])
    for repo in sorted(manifest):
        rdir = pathlib.Path(a.src) / repo
        slug = repo.replace("text_", "")
        short = "saylor-" + slug
        if not (rdir / "index.html").exists():
            print("no index.html", repo, file=sys.stderr); continue
        title, edition, toc = parse_toc(rdir / "index.html")
        lic_page = rdir / "s00-license.html"
        lic_text = re.sub(r"\s+", " ", LH.parse(str(lic_page)).getroot().text_content()) if lic_page.exists() else ""
        m = re.search(r"This text was adapted by .*?licensor\.", lic_text)
        book = {"title": title + (f", {edition}" if edition else ""), "language": "en", "license_url": LICENSE_URL,
                "license_name": "Creative Commons Attribution-NonCommercial-ShareAlike 3.0", "license": LICENSE,
                "license_statement": m.group(0) if m else None, "publisher": PUBLISHER, "slug": "saylor-" + slug, "book_uuid": None,
                "repo": repo, "source_commit": manifest[repo]["commit"], "source_commit_date": manifest[repo]["commit_date"],
                "source_url": manifest[repo]["source_url"], "repo_license_file": None, "n_modules": 0}
        seen = set()
        rows_s, rows_o, rows_i, rows_t = [], [], [], []
        for r in toc:
            f = r["file"] or ""
            mm = re.match(r"(s\d+(?:-\d+)?)-", f)
            if not mm or not (rdir / f).exists():
                if f and f != "s00-license.html":
                    n["missing_pages"] += 1
                continue
            mid = mm.group(1)
            if mid in seen:
                continue
            seen.add(mid)
            opener = bool(re.match(r"s\d+-00$", mid)) or r["toc_title"].lower() == "chapter introduction"
            try:
                pg = Page(rdir / f, short, mid, opener)
                pg.parse_objectives(); pg.parse_items(); pg.parse_terms()
            except Exception as e:
                n["parse_errors"] += 1
                print("parse error", repo, f, repr(e), file=sys.stderr); continue
            n["unmatched_answer_blocks"] += pg.unmatched_answers
            meta = pg.meta()
            mclass = "introduction" if opener else ("front-or-back-matter" if r["chapter_number"] is None else "section")
            rows_s.append(json.dumps({"module_id": mid, "unit_titles": [], "chapter_number": r["chapter_number"],
                                 "chapter_title": r["chapter_title"], "position_in_chapter": r["position_in_chapter"],
                                 "book_slug": book["slug"], "repo": short, "section_title": meta["title"] or r["toc_title"],
                                 "module_class": mclass, "n_objectives": meta["n_objectives"],
                                 "objective_source": meta["objective_source"], "objective_scope": meta["objective_scope"],
                                 "n_words": meta["n_words"], "n_figures": meta["n_figures"], "n_tables": meta["n_tables"],
                                 "n_examples": meta["n_examples"], "n_equations": meta["n_equations"],
                                 "n_exercises": meta["n_exercises"], "n_key_terms": meta["n_key_terms"], "language": "en",
                                 "source_file": f}, ensure_ascii=False) + "\n")
            book["n_modules"] += 1
            for o in pg.objectives:
                o["book_slugs"] = [book["slug"]]
                rows_o.append(json.dumps(o, ensure_ascii=False) + "\n")
            for it in pg.items:
                it["book_slugs"] = [book["slug"]]; it["section_title"] = meta["title"] or r["toc_title"]
                it["n_objectives_in_section"] = meta["n_objectives"]
                rows_i.append(json.dumps(it, ensure_ascii=False) + "\n")
            for t in pg.terms:
                t["book_slugs"] = [book["slug"]]; t["section_title"] = meta["title"] or r["toc_title"]
                rows_t.append(json.dumps(t, ensure_ascii=False) + "\n")
        if not rows_o and not rows_i:
            n["books_skipped_no_objectives_or_exercises"].append(repo)   # monographs without either feature
            continue
        fs.writelines(rows_s); fo.writelines(rows_o); fi.writelines(rows_i); ft.writelines(rows_t)
        n["sections"] += len(rows_s); n["objectives"] += len(rows_o); n["items"] += len(rows_i); n["key_terms"] += len(rows_t)
        fb.write(json.dumps(book, ensure_ascii=False) + "\n"); n["books"] += 1
    for f in (fb, fs, fo, fi, ft):
        f.close()
    print(json.dumps(n))

if __name__ == "__main__":
    main()
