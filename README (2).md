# Outage Detective

Replays Hadoop server logs as if live, raises an alert on a burst of problem lines, finds similar past incidents and suggests a cause and fix, citing incident IDs.

## Data
LogHub Hadoop (Zenodo record 8196385): 55 jobs labelled normal (11), machine down (28), network disconnection (7) and disk full (9). The 2k-line sample CSV was used only for early loading, replay and detection tests; it comes from one of the 55 jobs.

## Method
1. **Parse** each job's log files into time order, keeping the first exception line of a stack trace.
2. **Detect:** alert once per job when N WARN/ERROR/FATAL lines fall within a time window. Settings are chosen on the other 54 jobs (300 s and 5 lines every time).
3. **Past incidents:** one summary per failed job (top Drain3 templates, first errors, cause, fix guide), with job IDs removed.
4. **Retrieve** the top 3 by merging BM25 and all-MiniLM-L6-v2 + FAISS rankings. Numbers are masked.
5. **Diagnose** with gemini-3.1-flash-lite (temperature 0), returning JSON. IDs that were not retrieved are rejected.

**Evaluation:** leave one job out. The tested job is never among its past incidents, and its label and job ID are not put in the prompt.

## Results (run on 27 December 2026)

| Method | All failed jobs | Alerted failed jobs |
|---|---|---|
| Retrieval + LLM | 27/44 (61%) | 18/27 (67%) |
| Always "machine down" | 28/44 (64%) | 14/27 (52%) |
| Top-3 majority vote, no LLM | 34/44 (77%) | 22/27 (81%) |
| LLM without retrieval | 10/44 (23%) | 10/27 (37%) |

| Correct cause, all failed jobs | Machine down | Network disconnection | Disk full |
|---|---|---|---|
| Retrieval + LLM | 19/28 (68%) | 4/7 (57%) | 4/9 (44%) |
| Always "machine down" | 28/28 (100%) | 0/7 (0%) | 0/9 (0%) |
| Top-3 majority vote | 26/28 (93%) | 4/7 (57%) | 4/9 (44%) |
| LLM without retrieval | 0/28 (0%) | 6/7 (86%) | 4/9 (44%) |

- **Detector:** alerted on 27/44 failed jobs (61%); false alerts on 2/11 normal jobs (18%). The LLM called both false alerts "machine down".
- **Alert and correct cause together (retrieval + LLM):** 18/44 (41%).
- **"unknown" answers:** 4 with retrieval, 28 without. **Replies with invented IDs:** 0.
- **First error line to suggestion,** 27 alerted failed jobs, replay at 10x: median 17.7 s, 95th percentile 83.4 s. This includes replay waiting and excludes any API retry waits.
- **Cost per incident:** 1636 input + 133 output tokens on average (46 calls), $0.000609 at $0.25 / $1.50 per million tokens. The run used the free tier.

**Conclusion:** on this data the LLM step did not help. A vote over the retrieved incidents was more accurate and needs no LLM call.

## Limits
- Only three failure types, and a small, unbalanced dataset.
- **Fix quality has not yet been checked by hand.** The three fix guides are unreviewed drafts written by an AI assistant from general knowledge.
- Jobs from the same batch look alike and share a cause, so retrieval may recognise the batch rather than the failure.
- The count-based detector was preferred over an "unfamiliar lines" version after seeing both results, so its score may be optimistic.
- 3 failed jobs have no WARN/ERROR/FATAL lines and cannot be detected.
- One model, one prompt, one run.

## Run it (Google Colab)
Upload these files and `Hadoop.zip`, add the `GEMINI_API_KEY` secret, then:

```
!unzip -oq Hadoop.zip -d data
!pip install -q drain3 rank_bm25 sentence-transformers faiss-cpu google-genai
!python step_detect.py
from evaluate import run; run()
from demo import demo; demo()
```
