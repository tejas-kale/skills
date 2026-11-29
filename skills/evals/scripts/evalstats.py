#!/usr/bin/env python3
"""Statistics for LLM evals, from CSV files. Python 3.9+, standard library only.

Subcommands:
  kappa    Cohen's kappa between two annotators' labels (any categories).
  judge    A judge's TPR and TNR against gold labels, with the disagreeing rows.
  rate     A judge-scored pass rate corrected for the judge's errors (Rogan-Gladen),
           with a bootstrap 95% interval and an optional verdict against a threshold.
  cascade  The lowest proxy-confidence threshold at which a cheap model agrees with
           the expensive one at a target rate.

Binary labels may be written Pass/Fail, 1/0, true/false or yes/no, in any case.
Pass is the positive class: TPR = judge Pass among gold Pass, TNR = judge Fail among gold Fail.
Run `evalstats.py <subcommand> --help` for the options of each.
"""

import argparse
import csv
import math
import random
import sys

PASS_WORDS = {"pass", "1", "true", "yes", "y", "p"}
FAIL_WORDS = {"fail", "0", "false", "no", "n", "f"}

KAPPA_BANDS = [
    (0.0, "poor (worse than chance)"),
    (0.21, "slight"),
    (0.41, "fair"),
    (0.61, "moderate"),
    (0.81, "substantial"),
    (math.inf, "almost perfect"),
]


def die(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


def read_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return rows, reader.fieldnames or []


def column(rows, fields, name, path):
    if name not in fields:
        die(f"{path} has no column {name!r}; columns: {', '.join(fields)}")
    return [row[name].strip() for row in rows]


def to_binary(value, where):
    word = value.strip().lower()
    if word in PASS_WORDS:
        return 1
    if word in FAIL_WORDS:
        return 0
    die(f"{where}: {value!r} is not a Pass/Fail label")


def kappa_band(kappa):
    for upper, name in KAPPA_BANDS:
        if kappa < upper:
            return name
    return KAPPA_BANDS[-1][1]


def cohens_kappa(a, b):
    n = len(a)
    labels = sorted(set(a) | set(b))
    p_observed = sum(x == y for x, y in zip(a, b)) / n
    p_expected = sum((a.count(label) / n) * (b.count(label) / n) for label in labels)
    if p_expected == 1.0:
        return p_observed, p_expected, 1.0 if p_observed == 1.0 else float("nan")
    return p_observed, p_expected, (p_observed - p_expected) / (1 - p_expected)


def rates(gold, pred):
    positives = sum(gold)
    negatives = len(gold) - positives
    if positives == 0 or negatives == 0:
        return None, None
    true_pos = sum(1 for g, p in zip(gold, pred) if g == 1 and p == 1)
    true_neg = sum(1 for g, p in zip(gold, pred) if g == 0 and p == 0)
    return true_pos / positives, true_neg / negatives


def corrected(p_obs, tpr, tnr, min_denominator):
    denominator = tpr + tnr - 1
    if denominator < min_denominator:
        return None
    return min(1.0, max(0.0, (p_obs + tnr - 1) / denominator))


def resample_rate(rng, p, m):
    """Pass rate of a resampled batch of m verdicts with pass rate p."""
    if m <= 2000:
        return sum(rng.random() < p for _ in range(m)) / m
    draw = rng.gauss(p, math.sqrt(p * (1 - p) / m))  # normal approximation for large batches
    return min(1.0, max(0.0, draw))


def percentile(sorted_values, q):
    position = (len(sorted_values) - 1) * q
    low, high = math.floor(position), math.ceil(position)
    if low == high:
        return sorted_values[low]
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (position - low)


def cmd_kappa(args):
    rows, fields = read_rows(args.file)
    a = column(rows, fields, args.a, args.file)
    b = column(rows, fields, args.b, args.file)
    pairs = [(x, y) for x, y in zip(a, b) if x and y]
    skipped = len(a) - len(pairs)
    if not pairs:
        die("no row has both labels")
    if args.binary:
        pairs = [(to_binary(x, args.a), to_binary(y, args.b)) for x, y in pairs]
    p_observed, p_expected, kappa = cohens_kappa([x for x, _ in pairs], [y for _, y in pairs])
    print(f"items: {len(pairs)}" + (f" ({skipped} rows skipped for a missing label)" if skipped else ""))
    print(f"percent agreement (Po): {p_observed:.3f}")
    print(f"chance agreement (Pe): {p_expected:.3f}")
    if math.isnan(kappa):
        print("kappa: undefined (both annotators used one label throughout, yet disagree)")
    else:
        print(f"Cohen's kappa: {kappa:.3f} ({kappa_band(kappa)})")


def cmd_judge(args):
    rows, fields = read_rows(args.file)
    gold = [to_binary(v, f"{args.human} row {i + 2}") for i, v in enumerate(column(rows, fields, args.human, args.file))]
    pred = [to_binary(v, f"{args.judge} row {i + 2}") for i, v in enumerate(column(rows, fields, args.judge, args.file))]
    ids = column(rows, fields, args.id, args.file) if args.id else [str(i + 2) for i in range(len(rows))]
    tpr, tnr = rates(gold, pred)
    if tpr is None:
        die("the gold labels need at least one Pass and one Fail")
    positives = sum(gold)
    negatives = len(gold) - positives
    print(f"items: {len(gold)} (gold Pass {positives}, gold Fail {negatives})")
    print(f"TPR (judge Pass | gold Pass): {tpr:.3f}")
    print(f"TNR (judge Fail | gold Fail): {tnr:.3f}")
    print(f"TPR + TNR - 1: {tpr + tnr - 1:.3f}" + ("  (near chance: the rate correction will be unusable)" if tpr + tnr - 1 < 0.05 else ""))
    for count, label in ((positives, "Pass"), (negatives, "Fail")):
        if count < 30:
            print(f"note: only {count} gold {label} items; aim for 30 to 50 of each")
    false_pass = [i for i, g, p in zip(ids, gold, pred) if g == 0 and p == 1]
    false_fail = [i for i, g, p in zip(ids, gold, pred) if g == 1 and p == 0]
    print(f"false Pass (judge Pass, gold Fail): {len(false_pass)}" + (f": {', '.join(false_pass)}" if false_pass else ""))
    print(f"false Fail (judge Fail, gold Pass): {len(false_fail)}" + (f": {', '.join(false_fail)}" if false_fail else ""))


def cmd_rate(args):
    test_rows, test_fields = read_rows(args.test)
    gold = [to_binary(v, f"{args.human} row {i + 2}") for i, v in enumerate(column(test_rows, test_fields, args.human, args.test))]
    pred = [to_binary(v, f"{args.judge} row {i + 2}") for i, v in enumerate(column(test_rows, test_fields, args.judge, args.test))]
    batch_rows, batch_fields = read_rows(args.batch)
    batch = [to_binary(v, f"{args.pred} row {i + 2}") for i, v in enumerate(column(batch_rows, batch_fields, args.pred, args.batch))]
    if not batch:
        die(f"{args.batch} has no verdicts")
    tpr, tnr = rates(gold, pred)
    if tpr is None:
        die("the test labels need at least one Pass and one Fail")
    m = len(batch)
    p_obs = sum(batch) / m
    theta = corrected(p_obs, tpr, tnr, args.min_denominator)
    print(f"test items: {len(gold)}   TPR {tpr:.3f}   TNR {tnr:.3f}")
    print(f"batch: {m} verdicts, raw pass rate {p_obs:.3f}")
    if theta is None:
        print(f"corrected rate: unusable, TPR + TNR - 1 = {tpr + tnr - 1:.3f} is below {args.min_denominator}; improve the judge first")
        sys.exit(1)

    rng = random.Random(args.seed)
    n = len(gold)
    samples = []
    for _ in range(args.boot):
        idx = [rng.randrange(n) for _ in range(n)]
        boot_tpr, boot_tnr = rates([gold[i] for i in idx], [pred[i] for i in idx])
        if boot_tpr is None:
            continue
        boot_p = p_obs if args.fixed_batch else resample_rate(rng, p_obs, m)
        boot_theta = corrected(boot_p, boot_tpr, boot_tnr, args.min_denominator)
        if boot_theta is not None:
            samples.append(boot_theta)
    if len(samples) < args.boot * 0.9:
        print(f"warning: {args.boot - len(samples)} of {args.boot} bootstrap draws were unusable; the interval is unreliable")
    if not samples:
        die("no usable bootstrap draws")
    samples.sort()
    low, high = percentile(samples, 0.025), percentile(samples, 0.975)
    print(f"corrected pass rate: {theta:.3f}   95% interval [{low:.3f}, {high:.3f}]   width {high - low:.3f}")
    if args.threshold is not None:
        if low >= args.threshold:
            verdict = "meets the threshold even at the lower bound"
        elif high < args.threshold:
            verdict = "below the threshold even at the upper bound"
        else:
            verdict = "interval straddles the threshold: more test labels or a better judge, or a knowing ship-and-monitor call"
        print(f"threshold {args.threshold:.3f}: {verdict}")


def cmd_cascade(args):
    rows, fields = read_rows(args.file)
    confidence_text = column(rows, fields, args.confidence, args.file)
    match_text = column(rows, fields, args.match, args.file)
    items = []
    for i, (c, mt) in enumerate(zip(confidence_text, match_text)):
        try:
            confidence = float(c)
        except ValueError:
            die(f"{args.confidence} row {i + 2}: {c!r} is not a number")
        items.append((confidence, to_binary(mt, f"{args.match} row {i + 2}")))
    if not items:
        die("no rows")
    items.sort(key=lambda item: -item[0])
    n = len(items)
    best = None
    matches = 0
    for position, (confidence, match) in enumerate(items, start=1):
        matches += match
        group_ends = position == n or items[position][0] != confidence
        if group_ends and matches / position >= args.target:
            best = (confidence, position, matches / position)
    print(f"items: {n}   overall proxy-oracle agreement {sum(m for _, m in items) / n:.3f}   target {args.target:.3f}")
    if best is None:
        print("no threshold reaches the target: route everything to the oracle")
        return
    threshold, handled, agreement = best
    print(f"threshold: confidence >= {threshold:g}")
    print(f"proxy handles {handled} of {n} ({handled / n:.1%}), agreeing with the oracle on {agreement:.1%} of them")
    print(f"overall agreement with the oracle under the cascade: {(agreement * handled + (n - handled)) / n:.1%}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("kappa", help="Cohen's kappa between two annotators")
    p.add_argument("file", help="CSV with one row per item")
    p.add_argument("--a", required=True, help="column with annotator A's labels")
    p.add_argument("--b", required=True, help="column with annotator B's labels")
    p.add_argument("--binary", action="store_true", help="normalise Pass/Fail spellings (1/0, yes/no) before comparing")
    p.set_defaults(func=cmd_kappa)

    p = sub.add_parser("judge", help="a judge's TPR and TNR against gold labels")
    p.add_argument("file", help="CSV with gold labels and judge verdicts, one row per trace")
    p.add_argument("--human", required=True, help="column with gold labels")
    p.add_argument("--judge", required=True, help="column with judge verdicts")
    p.add_argument("--id", help="column with trace ids, used to list disagreements")
    p.set_defaults(func=cmd_judge)

    p = sub.add_parser("rate", help="corrected pass rate with a bootstrap 95%% interval")
    p.add_argument("--test", required=True, help="CSV of the judge's held-out test split")
    p.add_argument("--human", required=True, help="test column with gold labels")
    p.add_argument("--judge", required=True, help="test column with judge verdicts")
    p.add_argument("--batch", required=True, help="CSV of judge verdicts on new, unlabelled traces")
    p.add_argument("--pred", required=True, help="batch column with judge verdicts")
    p.add_argument("--threshold", type=float, help="minimum acceptable pass rate, for a verdict")
    p.add_argument("--boot", type=int, default=10000, help="bootstrap draws (default 10000)")
    p.add_argument("--seed", type=int, default=0, help="random seed (default 0)")
    p.add_argument("--fixed-batch", action="store_true", help="resample only the test split, holding the batch rate fixed")
    p.add_argument("--min-denominator", type=float, default=0.05, help="smallest usable TPR + TNR - 1 (default 0.05)")
    p.set_defaults(func=cmd_rate)

    p = sub.add_parser("cascade", help="proxy confidence threshold for a model cascade")
    p.add_argument("file", help="CSV with one held-out example per row")
    p.add_argument("--confidence", required=True, help="column with the proxy's confidence")
    p.add_argument("--match", required=True, help="column: 1 if the proxy's answer matches the oracle's, else 0")
    p.add_argument("--target", type=float, default=0.95, help="target agreement rate (default 0.95)")
    p.set_defaults(func=cmd_cascade)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
