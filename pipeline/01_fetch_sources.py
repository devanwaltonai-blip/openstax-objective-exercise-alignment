#!/usr/bin/env python3
"""Step 1. Fetch book sources from public GitHub repositories.

OpenStax: each book lives in a public repository named `osbooks-*` under github.com/openstax.
We take a shallow, blob-filtered, sparse clone (text only: collections/, modules/,
META-INF/, LICENSE, README) and record the exact commit so the corpus is reproducible.

Saylor Academy: each book of the 2012 book archive lives in a public repository named
`text_*` under github.com/saylordotorg, as one HTML page per section. We check out only
the top-level HTML pages (no images) with `--patterns`.

Usage:
  python3 01_fetch_sources.py --repos repos.txt --dest /path/to/openstax-clones --manifest data/source_manifest.json
  python3 01_fetch_sources.py --repos repos_saylor.txt --dest /path/to/saylor-clones \
      --manifest data/source_manifest_saylor.json --patterns '/*.html' '/README.md'
The repos file holds one `owner/name` per line.
"""
import argparse, json, os, subprocess, sys, time, datetime, pathlib

def run(cmd, cwd=None, timeout=900):
    return subprocess.run(cmd, cwd=cwd, timeout=timeout, capture_output=True, text=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--sleep", type=float, default=1.0, help="pause between clones (politeness)")
    ap.add_argument("--paths", nargs="*", default=["collections", "modules", "META-INF"],
                    help="folders to check out (cone mode)")
    ap.add_argument("--patterns", nargs="*", default=None,
                    help="gitignore-style patterns to check out instead of --paths (non-cone mode)")
    a = ap.parse_args()
    dest = pathlib.Path(a.dest); dest.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")
    manifest = []
    for line in open(a.repos):
        full = line.strip()
        if not full or full.startswith("#"): continue
        name = full.split("/")[-1]
        path = dest / name
        if not (path / ".git").exists():
            # refuse to clone if a colon-named entry sits in the working folder (git path-first quirk)
            if any(":" in p for p in os.listdir(dest)):
                sys.exit("colon-named entry in clone folder; aborting")
            r = subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse",
                                f"https://github.com/{full}", str(path)], cwd=str(dest), env=env,
                               capture_output=True, text=True, timeout=1200)
            if r.returncode != 0:
                print("FAILED", full, r.stderr[-300:], file=sys.stderr)
                manifest.append({"repo": full, "status": "clone_failed", "error": r.stderr[-300:]}); continue
            if a.patterns:
                run(["git", "sparse-checkout", "set", "--no-cone", *a.patterns], cwd=str(path))
            else:
                run(["git", "sparse-checkout", "set", *a.paths], cwd=str(path))
            time.sleep(a.sleep)
        sha = run(["git", "rev-parse", "HEAD"], cwd=str(path)).stdout.strip()
        date = run(["git", "log", "-1", "--format=%cI"], cwd=str(path)).stdout.strip()
        lic_first = ""
        lp = path / "LICENSE"
        if lp.exists():
            lic_first = next((l.strip() for l in lp.read_text(errors="replace").splitlines() if l.strip()), "")
        manifest.append({"repo": full, "status": "ok", "commit": sha, "commit_date": date,
                         "license_file_first_line": lic_first,
                         "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                         "source_url": f"https://github.com/{full}/tree/{sha}"})
        print(full, sha[:10], lic_first[:60])
    pathlib.Path(a.manifest).write_text(json.dumps(manifest, indent=1))
    print(len(manifest), "repos in manifest")

if __name__ == "__main__":
    main()
