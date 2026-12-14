"""
Module 3 - how far above normal are the minutes-entered-as-hours tickets?   SYNTHETIC data.

After the exact and repeated-id duplicates are removed, divide every closed ticket's resolution time by the median for its
priority, and compare the 12 tickets that tickets_pipeline.clean() identifies as unit errors with all the others.
"""
import tickets_pipeline as tp


def main():
    raw = tp.load_raw()
    _, report = tp.clean(raw)
    ids = set(report["unit_error_ticket_ids"])
    d = raw.drop_duplicates().drop_duplicates(subset="ticket_id", keep="first").copy()
    d["median_for_priority"] = d.groupby("priority")["resolution_hours"].transform("median")
    d["ratio"] = d["resolution_hours"] / d["median_for_priority"]
    bad = d[d["ticket_id"].isin(ids)]
    rest = d[~d["ticket_id"].isin(ids) & d["resolution_hours"].notna()]
    print(f"unit-error tickets: {len(bad)}")
    print(f"  ratio to the median for their priority: min {bad['ratio'].min():.1f}, median {bad['ratio'].median():.1f}, max {bad['ratio'].max():.1f}")
    print(f"all other closed tickets: {len(rest)}")
    print(f"  largest ratio among them: {rest['ratio'].max():.1f}")
    gap = bad["ratio"].min() / rest["ratio"].max()
    print(f"the smallest unit-error ratio is {gap:.1f} times the largest ordinary ratio, so a cut-off between them separates the two groups")


if __name__ == "__main__":
    main()
