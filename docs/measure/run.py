#!/usr/bin/env python3
"""T4 measurement: decider (Jev noul) vs grep on hand-labelled prompts.

Run from the ledger repo root, in a shell that exports TYPESAFE_API_KEY:

  docs/measure/run.py snapshot <project-root> docs/measure/<name>   freeze the heads + Hazards
  docs/measure/run.py list     docs/measure/<name>                  candidate ids to label with
  docs/measure/run.py run      docs/measure/<name> <prompts.tsv>    score, then sweep thresholds
    --grep-only   print the grep baseline and its misses without calling the decider
    --fresh       ignore cached scores and POST again
    --misses=0.70 list every prompt whose surfaced set differs from its label at that threshold

The snapshot is a frozen mini-project (ledger.toml, the ledger heads, CLAUDE.md reduced to its
Hazards block) so line numbers and labels stay valid while the real project moves on.

prompts.tsv columns: id, kind, expected, prompt.  kind is free text (one, multi, noise, hazard);
expected is ids from `list` separated by ';' (empty for noise); '\\n' in prompt is a newline.
Lines starting with '#' are skipped.

Decider calls bypass the per-project enabled flag (this is a measurement, not a hook) but use
the global backend from ~/.config/ledger/config.toml. One POST per prompt; raw scores are cached in
<snapshot>/scores.json so the threshold sweep re-runs for free; a prompt is re-scored when its text
or any candidate line changes (--fresh re-scores everything).
"""
import csv
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "..", "..", "bin", "ledger")

loader = importlib.machinery.SourceFileLoader("ledger_cli", BIN)
spec = importlib.util.spec_from_loader("ledger_cli", loader)
L = importlib.util.module_from_spec(spec)
loader.exec_module(L)

THRESHOLDS = [t / 100 for t in range(30, 95, 5)]


def ids_of(cands):
    """where -> short id: the line's keyword (kw#2 on a repeat), or hazard:<line>."""
    out, seen = {}, {}
    for where, raw, kw, body, kind in cands:
        if kind == "hazard":
            i = "hazard:" + where.split(":")[1].split()[0]
        else:
            seen[kw] = seen.get(kw, 0) + 1
            i = kw if seen[kw] == 1 else "%s#%d" % (kw, seen[kw])
        out[where] = i
    return out


def snapshot(src, dst):
    m = L.Manifest(src)
    os.makedirs(os.path.join(dst, "tasks"), exist_ok=True)
    if os.path.exists(os.path.join(src, "ledger.toml")):
        shutil.copy(os.path.join(src, "ledger.toml"), dst)
    for name, s in m.ledgers.items():
        p = os.path.join(src, s["file"])
        if os.path.exists(p):
            os.makedirs(os.path.dirname(os.path.join(dst, s["file"])), exist_ok=True)
            shutil.copy(p, os.path.join(dst, s["file"]))
    claude = L.read(os.path.join(src, "CLAUDE.md")) or ""
    hz = [l for n, l in dict(L.sections(claude)).get("Hazards", []) if L.BULLET.match(l) and "<system>" not in l]
    L.write(os.path.join(dst, "CLAUDE.md"), "## Hazards\n\n" + "\n".join(hz) + "\n")
    print("snapshot %s -> %s: %d ledger files, %d hazard lines" % (src, dst, len(m.ledgers), len(hz)))


def list_ids(root):
    cands = L.candidates(L.Manifest(root), root)
    ids = ids_of(cands)
    for where, raw, kw, body, kind in cands:
        print("%-28s %-26s %s" % (ids[where], where, raw[:90]))
    print("%d candidates" % len(cands))


def load_prompts(path, valid):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"):
            exp = {e.strip() for e in r["expected"].split(";") if e.strip()}
            bad = exp - valid
            if bad:
                sys.exit("prompt %s: unknown expected id(s) %s" % (r["id"], sorted(bad)))
            rows.append((r["id"], r["kind"], exp, r["prompt"].replace("\\n", "\n")))
    return rows


def grep_hits(root, text):
    out = io.StringIO()
    L.surface(root, text, out)
    lines = out.getvalue().splitlines()[1:]
    return {l.strip().split("  ")[0] for l in lines}


def score(root, rows, cands, fresh):
    cache_path = os.path.join(root, "scores.json")
    cache = {} if fresh else (json.load(open(cache_path)) if os.path.exists(cache_path) else {})
    backend = L.decider_backend()
    cset = hashlib.sha1("\n".join(raw for where, raw, kw, body, kind in cands).encode()).hexdigest()
    need = [r for r in rows if cache.get(r[0], {}).get("hash") != hashlib.sha1((r[3] + cset).encode()).hexdigest()
            or cache[r[0]].get("error")]
    if need and not (backend and backend["key_set"]):
        sys.exit("decider: %s; %d prompts need scoring" % ("no backend" if not backend else "key unset", len(need)))
    for pid, kind, exp, text in need:
        entry = {"hash": hashlib.sha1((text + cset).encode()).hexdigest(), "scores": {}, "ms": 0, "error": None}
        if L.prompt_words(text):
            t0 = time.perf_counter()
            try:
                model, scored = L.decider_scores(cands, text, backend)
                entry["model"] = model
                entry["scores"] = {where: noul for noul, where, raw in scored}
            except L.DeciderError as e:
                entry["error"] = str(e)
            entry["ms"] = round((time.perf_counter() - t0) * 1000)
        cache[pid] = entry
        print("  scored %s: %s %d ms" % (pid, entry["error"] or "%d scores" % len(entry["scores"]), entry["ms"]), file=sys.stderr)
    json.dump(cache, open(cache_path, "w"), indent=1, sort_keys=True)
    return cache


def metrics(pred, exp):
    """pred, exp: prompt id -> set of candidate ids. Micro P/R/F1 plus exact-set and noise-silence counts."""
    tp = fp = fn = exact = noise = quiet = 0
    for pid, e in exp.items():
        p = pred.get(pid, set())
        tp += len(p & e)
        fp += len(p - e)
        fn += len(e - p)
        exact += p == e
        if not e:
            noise += 1
            quiet += not p
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return prec, rec, f1, exact, quiet, noise


def run(root, prompts, fresh, grep_only, misses):
    cands = L.candidates(L.Manifest(root), root)
    ids = ids_of(cands)
    rows = load_prompts(prompts, set(ids.values()))
    exp = {pid: e for pid, kind, e, text in rows}
    grep = {pid: {ids[w] for w in grep_hits(root, text) if w in ids} for pid, kind, e, text in rows}
    if grep_only:
        p, r, f, ex, q, n = metrics(grep, exp)
        print("%d prompts, %d candidates; grep only: P %.2f  R %.2f  F1 %.2f  exact %d/%d  quiet %d/%d"
              % (len(rows), len(cands), p, r, f, ex, len(rows), q, n))
        for pid, kind, e, text in rows:
            if grep[pid] != e:
                print("  %s %-6s exp=%s grep=%s" % (pid, kind, ";".join(sorted(e)) or "-", ";".join(sorted(grep[pid])) or "-"))
        return
    cache = score(root, rows, cands, fresh)
    errors = [(pid, c["error"]) for pid, c in cache.items() if c["error"]]
    lat = sorted(c["ms"] for c in cache.values() if c["ms"])
    models = {c.get("model") for c in cache.values() if c.get("model")}

    fmt = "| %-10s | %5s | %5s | %5s | %5s | %6s |"
    sep = "+------------+-------+-------+-------+-------+--------+"
    print("%d prompts, %d candidates, model %s" % (len(rows), len(cands), ",".join(sorted(models)) or "-"))
    print("decider fallbacks: %d %s" % (len(errors), errors[:5] if errors else ""))
    if lat:
        print("latency ms: median %d  p95 %d  max %d" % (lat[len(lat) // 2], lat[int(len(lat) * 0.95) - 1], lat[-1]))
    print(sep)
    print(fmt % ("mode", "P", "R", "F1", "exact", "quiet"))
    print(sep)
    p, r, f, ex, q, n = metrics(grep, exp)
    print(fmt % ("grep", "%.2f" % p, "%.2f" % r, "%.2f" % f, "%d/%d" % (ex, len(rows)), "%d/%d" % (q, n)))
    for t in THRESHOLDS:
        pred = {}
        for pid, c in cache.items():
            top = sorted(((v, w) for w, v in c["scores"].items() if v >= t), reverse=True)[:L.SURFACE_MAX]
            pred[pid] = {ids[w] for v, w in top}
        p, r, f, ex, q, n = metrics(pred, exp)
        print(fmt % ("noul>=%.2f" % t, "%.2f" % p, "%.2f" % r, "%.2f" % f, "%d/%d" % (ex, len(rows)), "%d/%d" % (q, n)))
    print(sep)
    print("exact = prompts whose surfaced set equals the label; quiet = noise prompts that surfaced nothing")
    if misses is not None:
        print("misses at noul>=%.2f (+ surfaced but not labelled, - labelled but not surfaced, with its noul):" % misses)
        for pid, kind, e, text in rows:
            sc = {ids[w]: v for w, v in cache[pid]["scores"].items()}
            pred = {i for i, v in sc.items() if v >= misses}
            if pred != e:
                diff = ["+%s %.2f" % (i, sc[i]) for i in sorted(pred - e)] + ["-%s %.2f" % (i, sc.get(i, 0)) for i in sorted(e - pred)]
                print("  %s %-6s %s  | %s" % (pid, kind, " ".join(diff), text[:70].replace("\n", " ")))


if __name__ == "__main__":
    a = sys.argv[1:]
    fresh = "--fresh" in a
    grep_only = "--grep-only" in a
    misses = next((float(x.split("=")[1]) for x in a if x.startswith("--misses=")), None)
    a = [x for x in a if not x.startswith("--")]
    if a[:1] == ["snapshot"] and len(a) == 3:
        snapshot(a[1], a[2])
    elif a[:1] == ["list"] and len(a) == 2:
        list_ids(a[1])
    elif a[:1] == ["run"] and len(a) == 3:
        run(a[1], a[2], fresh, grep_only, misses)
    else:
        sys.exit(__doc__)
