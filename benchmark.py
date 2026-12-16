import json, time, statistics, sys
from pathlib import Path
from engine import parse, issues

truth = json.loads(Path("truth.json").read_text())
docs = {name: Path("samples", name).read_text() for name in truth}
times = []
for _ in range(100):
    for text in docs.values():
        start = time.perf_counter_ns()
        parse(text)
        times.append((time.perf_counter_ns() - start) / 1000)


def exact(results):
    return sum(
        value == results[name].get(k)
        for name, row in truth.items()
        for k, value in row.items()
    )


initial = {n: parse(t) for n, t in docs.items()}
total = sum(map(len, truth.values()))
print(
    f"Local parser: {exact(initial)}/{total} exact fields, {sum(bool(issues(v)) for v in initial.values())} documents flagged out of {len(docs)}."
)
print(
    f"Median parser time: {statistics.median(times):.2f} microseconds per document (100 passes)."
)
if len(sys.argv) > 1:
    reviewed = {
        d["name"]: d["fields"]
        for d in json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))
        if d["status"] == "Approved"
    }
    if not truth.keys() <= reviewed.keys():
        sys.exit("Approve all six samples first.")
    print(
        f"After review: {exact(reviewed)}/{total} exact. Net errors removed: {exact(reviewed)-exact(initial)}."
    )
if len(sys.argv) == 4:
    manual, assisted = map(float, sys.argv[2:])
    if manual > 0 and assisted >= 0:
        print(
            f"Observed time saved: {manual-assisted:.1f}s ({100*(manual-assisted)/manual:.1f}%)."
        )
