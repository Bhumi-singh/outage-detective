from functools import lru_cache
from drain3 import TemplateMiner
from drain3.template_miner_config import TemplateMinerConfig
from drain3.masking import MaskingInstruction
from parser import *

labels = read_labels("data/abnormal_label.txt")
jobs = {j: read_job("data/" + j)[0] for j in labels}
bad = {j: d[d.Level.isin(["WARN", "ERROR", "FATAL"])] for j, d in jobs.items()}

def new_miner():
    cfg = TemplateMinerConfig(); cfg.profiling_enabled = False
    cfg.masking_instructions = [MaskingInstruction(r"\d+", "N")]
    return TemplateMiner(config=cfg)

@lru_cache(None)
def normal_miner(excluded):               # learns what NORMAL jobs complain about
    m = new_miner()
    for j in sorted(labels):
        if labels[j] == "normal" and j not in excluded:
            for c in bad[j].Content: m.add_log_message(c)
    return m

@lru_cache(None)
def peak_times(job, excluded, window, novel):
    d = bad[job]
    if novel:
        m = normal_miner(excluded)
        d = d[pd.Series([m.match(c, full_search_strategy="fallback") is None for c in d.Content], index=d.index, dtype=bool)]
    return list(d.ts)

def first_alert(times, window, threshold):   # one alert per job
    q = []
    for t in times:
        q = [x for x in q if (t - x).total_seconds() <= window] + [t]
        if len(q) >= threshold: return t
    return None

def fit(test_job, novel):
    train = [j for j in labels if j != test_job]
    best = None
    for w in (30, 60, 120, 300):
        for th in (1, 2, 3, 5, 8, 10, 15, 20):
            hit, n = {True: 0, False: 0}, {True: 0, False: 0}
            for j in train:
                ex = frozenset(x for x in (test_job, j) if labels[x] == "normal")
                failed = labels[j] != "normal"
                n[failed] += 1
                alerted = first_alert(peak_times(j, ex, w, novel), w, th) is not None
                hit[failed] += alerted == failed
            score = (hit[True]/n[True] + hit[False]/n[False]) / 2
            if best is None or score > best[0]: best = (score, w, th)
    return best[1], best[2]

def evaluate(novel):
    out = []
    for j in labels:
        w, th = fit(j, novel)
        ex = frozenset([j]) if labels[j] == "normal" else frozenset()
        out.append((j, labels[j], w, th, first_alert(peak_times(j, ex, w, novel), w, th)))
    return pd.DataFrame(out, columns=["job", "label", "window", "threshold", "alert"])
