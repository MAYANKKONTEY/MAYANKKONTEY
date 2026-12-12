"""Recounts profile stats from local clones. Run: python3 count.py <clones-dir> <linguist-dir>"""
import sys, os, re, subprocess, collections, json, yaml
clones, rules = sys.argv[1], sys.argv[2] + "/lib/linguist/"
load = lambda f: yaml.safe_load(open(rules + f))
langs = load("languages.yml")
skip = [re.compile(p) for p in load("vendor.yml") + load("documentation.yml")]
by_ext, by_name = collections.defaultdict(list), {}
for name, d in langs.items():
    for e in d.get("extensions", []): by_ext[e.lower()].append(name)
    for f in d.get("filenames", []): by_name[f] = name
pick = {".ts": "TypeScript", ".tsx": "TSX", ".js": "JavaScript", ".h": "C", ".html": "HTML", ".py": "Python",
        ".sql": "SQL", ".md": "Markdown", ".json": "JSON", ".yml": "YAML", ".cs": "C#", ".m": "Objective-C", ".r": "R", ".css": "CSS"}
size, unknown, months, claude = collections.Counter(), collections.Counter(), collections.Counter(), 0
for repo in sorted(os.listdir(clones)):
    root = os.path.join(clones, repo)
    git = lambda *a: subprocess.run(["git", "-C", root, *a], capture_output=True, text=True).stdout
    for path in git("ls-files", "-z").split("\0"):
        full = os.path.join(root, path)
        if not path or os.path.islink(full) or not os.path.isfile(full) or any(r.search(path) for r in skip): continue
        base = os.path.basename(path); ext = os.path.splitext(base)[1].lower()
        lang = by_name.get(base) or pick.get(ext) or (by_ext[ext][0] if len(by_ext.get(ext, [])) >= 1 else None)
        if not lang: unknown[ext] += 1; continue
        d = langs.get(lang, {})
        if d.get("type") not in ("programming", "markup"): continue
        head = open(full, "rb").read(4000)
        if b"\0" in head or b"@generated" in head or ".min." in base: continue
        size[d.get("group", lang)] += os.path.getsize(full)     # TSX counts as TypeScript
    for line in git("log", "--since=2026-01-01T00:00:00+05:30", "--date=iso-local", "--format=%ad|%ae").splitlines():
        date, email = line.split("|")
        months[int(date[5:7])] += 1
        claude += email == "noreply@anthropic.com"
total = sum(size.values())
print(json.dumps({"languages": [(l, round(100 * n / total, 1), n) for l, n in size.most_common()],
                  "months": [months[m] for m in range(1, 13)], "commits": sum(months.values()),
                  "by_claude": claude, "unknown": unknown.most_common(8)}))
