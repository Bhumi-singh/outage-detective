import re
import numpy as np
from collections import Counter
from rank_bm25 import BM25Okapi
from incidents import *

past = past_incidents()
det = pd.read_csv("detect_count.csv", parse_dates=["alert"]).set_index("job")

def text_of(s):   # numbers masked, so host names and run numbers count for less
    return re.sub(r"\d+", "N", " ".join(s["first_errors"] + s["top_templates"])) or "no error lines"

def query_for(job):   # only what had been seen when the alert fired
    t = det.alert[job]
    return text_of(summarise(job, upto=None if pd.isna(t) else t))

words = lambda s: re.findall(r"[a-z]+", s.lower())
_model = None

def retrieve(job, k=3, use_embeddings=True):
    global _model
    pool = [p for p in past if p["job"] != job]          # leave this job out
    docs, q = [text_of(p) for p in pool], query_for(job)
    rankings = [np.argsort(-BM25Okapi([words(d) for d in docs]).get_scores(words(q)), kind="stable")]
    if use_embeddings:
        import faiss
        from sentence_transformers import SentenceTransformer
        _model = _model or SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        vec = _model.encode(docs, normalize_embeddings=True)
        index = faiss.IndexFlatIP(vec.shape[1]); index.add(vec)
        rankings.append(index.search(_model.encode([q], normalize_embeddings=True), len(docs))[1][0])
    score = Counter()
    for order in rankings:                                # merge the two rankings
        for rank, i in enumerate(order): score[int(i)] += 1 / (60 + rank)
    return [pool[i] for i, _ in score.most_common(k)]

def check(use_embeddings=True):
    failed = [j for j in det.index if det.label[j] != "normal"]
    ok = {j: Counter(p["cause"] for p in retrieve(j, use_embeddings=use_embeddings)).most_common(1)[0][0] == det.label[j] for j in failed}
    for name, group in [("all failed jobs", failed), ("alerted jobs only", [j for j in failed if pd.notna(det.alert[j])])]:
        print(f"\nMajority vote of top 3, {name}: {sum(ok[j] for j in group)}/{len(group)}")
        for c in sorted(set(det.label[group])):
            g = [j for j in group if det.label[j] == c]
            print(f"  {c}: {sum(ok[j] for j in g)}/{len(g)}")
