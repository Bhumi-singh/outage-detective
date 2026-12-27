from detector import *
for novel, name in [(False, "Count all bad lines"), (True, "Count unfamiliar bad lines")]:
    r = evaluate(novel)
    f = r[r.label != "normal"]; n = r[r.label == "normal"]
    print(f"\n{name} (leave-one-job-out)")
    print(f"  failed jobs alerted: {f.alert.notna().sum()}/{len(f)}   false alerts on normal jobs: {n.alert.notna().sum()}/{len(n)}")
    for lab, g in f.groupby("label"): print(f"    {lab}: {g.alert.notna().sum()}/{len(g)}")
    print("  chosen settings:", r.groupby(["window","threshold"]).size().to_dict())
    r.to_csv(f"detect_{'novel' if novel else 'count'}.csv", index=False)
