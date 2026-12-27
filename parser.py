import re, glob, os
import pandas as pd
LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d,\d{3}) (\w+) \[(.*?)\] (\S+): ?(.*)$")
LABELS = {"Normal:": "normal", "Machine down:": "machine down",
          "Network disconnection:": "network disconnection", "Disk full:": "disk full"}

def read_labels(path):
    labels, current = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line in LABELS: current = LABELS[line]
        elif line.startswith("+ application_"): labels[line[2:]] = current
    return labels

def read_job(folder):
    rows, extra, got = [], 0, False
    for f in sorted(glob.glob(os.path.join(folder, "*.log"))):
        for text in open(f, encoding="utf-8", errors="replace"):
            m = LINE.match(text.rstrip("\r\n"))
            if m: rows.append(list(m.groups())); got = False
            elif text.strip():                  # stack-trace line, no timestamp
                extra += 1
                s = text.strip()
                if rows and not got and re.search(r"(Exception|Error)\b", s) and not s.startswith("at "):
                    rows[-1][4] += " | " + s[:200]; got = True
    df = pd.DataFrame(rows, columns=["ts", "Level", "Process", "Component", "Content"])
    df["ts"] = pd.to_datetime(df.ts, format="%Y-%m-%d %H:%M:%S,%f")
    df = df.sort_values("ts", kind="stable").reset_index(drop=True)
    df["LineId"] = df.index + 1
    return df, extra
