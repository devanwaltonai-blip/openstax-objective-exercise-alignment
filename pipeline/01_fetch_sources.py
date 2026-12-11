#!/usr/bin/env python3
"""Step 1. Fetch OpenStax book sources from OpenStax's public GitHub repositories.

Each book lives in a public repository named `osbooks-*` under github.com/openstax.
We take a shallow, blob-filtered, sparse clone (text only: collections/, modules/,
META-INF/, LICENSE, README) and record the exact commit so the corpus is reproducible.

Usage:  python3 01_fetch_sources.py --repos repos.txt --dest /path/to/clones --manifest data/source_manifest.json
`repos.txt` holds one `openstax/osbooks-...` name per line (see pipeline/repos.txt).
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
            run(["git", "sparse-checkout", "set", "collections", "modules", "META-INF"], cwd=str(path))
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
