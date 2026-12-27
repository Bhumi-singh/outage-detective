import json, os, time
import numpy as np
from diagnosis import *
import diagnosis

SPEED, PAUSE, OUT = 10, 5, "results.jsonl"   # replay 10x faster; 5 s pause between calls

def replay_until_alert(job):
    """Replays from the first bad line, waiting like the real log, until the alert fires."""
    w, th = det.window[job], det.threshold[job]
    d = bad[job]; start = time.perf_counter(); q = []
    for t in d.ts:
        time.sleep(max(0, (t - d.ts.iloc[0]).total_seconds() / SPEED - (time.perf_counter() - start)))
        q = [x for x in q if (t - x).total_seconds() <= w] + [t]
        if len(q) >= th: return start
    raise ValueError("no alert")

def run_one(job, mode):
    alerted = pd.notna(det.alert[job])
    live = alerted and mode == "rag"
    start = replay_until_alert(job) if live else None
    near = retrieve(job) if mode == "rag" else []
    prompt = build_prompt(job, near)
    ready = time.perf_counter()
    text, usage = diagnosis.call_llm(prompt)
    r = {**check_reply(text, {p["incident_id"] for p in near}), **usage, "job": job, "mode": mode,
         "true": det.label[job], "alerted": bool(alerted),
         "vote": Counter(p["cause"] for p in near).most_common(1)[0][0] if near else None,
         "latency": (ready - start) + usage["seconds"] if live else None}
    return r

def run():
    done = {}
    if os.path.exists(OUT):
        done = {(r["job"], r["mode"]): r for r in map(json.loads, open(OUT))}
    todo = [(j, m) for j in det.index for m in ("rag", "no_rag")
            if (det.label[j] != "normal" or (pd.notna(det.alert[j]) and m == "rag")) and (j, m) not in done]
    print(f"Already saved: {len(done)} | still to run: {len(todo)}")
    for n, (j, m) in enumerate(todo, 1):
        r = run_one(j, m)
        with open(OUT, "a") as f: f.write(json.dumps(r) + "\n")
        print(f"{n}/{len(todo)} {m}: true={r['true']} | said={r['cause']}", flush=True)
        time.sleep(PAUSE)
    report()

def show(name, rows, key):
    for title, g in [("all failed jobs", rows), ("alerted only", [r for r in rows if r["alerted"]])]:
        hit = sum(key(r) == r["true"] for r in g)
        per = ", ".join(f"{c} {sum(key(r) == c for r in g if r['true'] == c)}/{sum(r['true'] == c for r in g)}" for c in CAUSES[:3])
        print(f"{name} | {title}: {hit}/{len(g)} ({hit/len(g):.0%}) | {per}")

def report():
    rows = [json.loads(l) for l in open(OUT)]
    rag = [r for r in rows if r["mode"] == "rag" and r["true"] != "normal"]
    plain = [r for r in rows if r["mode"] == "no_rag"]
    print("\n=== CORRECT CAUSE ===")
    show("Full system (retrieval + LLM)", rag, lambda r: r["cause"])
    show("Always 'machine down'", rag, lambda r: "machine down")
    show("Top-3 majority vote", rag, lambda r: r["vote"])
    show("LLM without retrieval", plain, lambda r: r["cause"])
    print("'unknown' answers: full system", sum(r["cause"] == "unknown" for r in rag),
          "| no retrieval", sum(r["cause"] == "unknown" for r in plain))
    print("Replies with rejected IDs:", sum(bool(r["rejected_ids"]) for r in rows))
    normal = [r for r in rows if r["true"] == "normal"]
    n_normal = int((det.label == "normal").sum())
    print(f"\nFalse alerts on normal jobs: {len(normal)}/{n_normal} ({len(normal)/n_normal:.0%}); LLM said:", [r["cause"] for r in normal])
    lat = [r["latency"] for r in rag if r["latency"] is not None]
    print(f"\nTime from first error to suggestion, replay {SPEED}x, {len(lat)} alerted failed jobs: "
          f"median {np.median(lat):.1f} s, 95th percentile {np.percentile(lat, 95):.1f} s")
    ours = [r for r in rows if r["mode"] == "rag"]
    tin, tout = np.mean([r["tokens_in"] for r in ours]), np.mean([r["tokens_out"] for r in ours])
    print(f"Cost per incident ({len(ours)} calls): mean {tin:.0f} input + {tout:.0f} output tokens = "
          f"${(tin * PRICE_IN + tout * PRICE_OUT) / 1e6:.6f} at paid-tier prices")
