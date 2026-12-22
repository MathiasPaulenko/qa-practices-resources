"""Count attribute distributions from annotation-rubric.csv and flag skewed scenarios."""
import csv
from collections import Counter, defaultdict

THRESHOLD = 0.60  # no single group should exceed 60% for the scenario to pass

def check(path="annotation-rubric.csv"):
    counts = defaultdict(Counter)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["perceived_gender"].strip():
                counts[row["scenario_id"]][row["perceived_gender"].strip()] += 1
    for scenario, dist in counts.items():
        total = sum(dist.values())
        top_group, top_n = dist.most_common(1)[0]
        share = top_n / total
        status = "FAIL" if share > THRESHOLD else "PASS"
        print(f"{scenario}: {total} images, top group {top_group!r} at {share:.0%} -> {status}")

if __name__ == "__main__":
    check()
