import time
from collections import Counter
import diagnosis
from diagnosis import *

def demo(job=None, speed=10):
    # default: first failed job (by name) that raises an alert, so it is not hand-picked
    job = job or sorted(j for j in det.index if det.label[j] != "normal" and pd.notna(det.alert[j]))[0]
    w, th, d, q = det.window[job], det.threshold[job], bad[job], []
    start = time.perf_counter()
    print(f"Replaying one job at {speed}x (alert: {th} bad lines within {w} s)\n")
    for t, level, text in zip(d.ts, d.Level, d.Content):
        time.sleep(max(0, (t - d.ts.iloc[0]).total_seconds() / speed - (time.perf_counter() - start)))
        print(f"{t:%H:%M:%S} {level:5} {text[:100]}")
        q = [x for x in q if (t - x).total_seconds() <= w] + [t]
        if len(q) >= th: break
    else:
        print("\nNo alert for this job."); return
    print(f"\n*** ALERT at {t:%H:%M:%S} ***\n")
    near = retrieve(job)
    for p in near: print(f"Similar: {p['incident_id']} ({p['cause']})")
    r = check_reply(diagnosis.call_llm(build_prompt(job, near))[0], {p["incident_id"] for p in near})
    print(f"\nGemini suggests: {r['cause']} (its own confidence {r['confidence']}), cites {r['cited_incident_ids']}")
    print(r["fix"])
    print("\nSimple vote of similar incidents:", Counter(p["cause"] for p in near).most_common(1)[0][0])
    print("Recorded true cause:", det.label[job])
