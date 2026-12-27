import re, json, hashlib
from detector import *

ID = re.compile(r"(application|appattempt|job|attempt|container|task)_\d+[\w]*|\b14\d{11}\b")
clean = lambda s: ID.sub("<ID>", s)[:300]

def guides():
    parts = open("fix_guides.md", encoding="utf-8").read().split("\n## ")[1:]
    return {p.split("\n")[0].strip(): p.split("\n", 1)[1].strip() for p in parts}

def summarise(job, upto=None):            # upto = only use lines seen by this time
    d = bad[job] if upto is None else bad[job][bad[job].ts <= upto]
    m = new_miner(); ids = [m.add_log_message(clean(c))["cluster_id"] for c in d.Content]
    text = {c.cluster_id: c.get_template() for c in m.drain.clusters}
    top = pd.Series(ids, dtype=int).value_counts().head(5)
    return {"top_templates": [f"{n}x {text[i]}" for i, n in top.items()],
            "first_errors": [f"{l} {clean(c)}" for l, c in zip(d.Level.head(5), d.Content.head(5))]}

def past_incidents():
    g, out = guides(), []
    failed = sorted((j for j in labels if labels[j] != "normal"), key=lambda j: hashlib.md5(j.encode()).hexdigest())
    for i, j in enumerate(failed, 1):     # IDs in scrambled order so they give no hint
        out.append({"incident_id": f"INC-{i:03d}", "job": j, **summarise(j),
                    "cause": labels[j], "fix": g[labels[j]]})
    return out
