"""Tests for evalstats.py, through its command line: CSV files in, a report out."""

import csv
import re
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).with_name("evalstats.py")


def write_csv(path, header, rows):
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    return str(path)


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr


def number_after(label, text):
    return float(re.search(re.escape(label) + r"\s*([-0-9.]+)", text).group(1))


def test_kappa_matches_the_worked_example(tmp_path):
    # 75 both Pass, 10 A Pass / B Fail, 5 A Fail / B Pass, 10 both Fail: Po 0.85, Pe 0.71, kappa ~0.48
    rows = [["Pass", "Pass"]] * 75 + [["Pass", "Fail"]] * 10 + [["Fail", "Pass"]] * 5 + [["Fail", "Fail"]] * 10
    path = write_csv(tmp_path / "labels.csv", ["a", "b"], rows)
    code, out = run("kappa", path, "--a", "a", "--b", "b")
    assert code == 0
    assert number_after("(Po):", out) == 0.85
    assert number_after("(Pe):", out) == 0.71
    assert abs(number_after("Cohen's kappa:", out) - 0.483) < 0.001
    assert "moderate" in out


def test_kappa_skips_missing_labels_and_normalises_binary(tmp_path):
    rows = [["1", "pass"], ["0", "FAIL"], ["", "pass"], ["yes", "no"]]
    path = write_csv(tmp_path / "labels.csv", ["a", "b"], rows)
    code, out = run("kappa", path, "--a", "a", "--b", "b", "--binary")
    assert code == 0
    assert "items: 3 (1 rows skipped" in out


def test_judge_reports_rates_and_disagreeing_ids(tmp_path):
    rows = [["t1", "Pass", "Pass"], ["t2", "Pass", "Fail"], ["t3", "Fail", "Fail"], ["t4", "Fail", "Pass"], ["t5", "Pass", "Pass"]]
    path = write_csv(tmp_path / "dev.csv", ["id", "human", "judge"], rows)
    code, out = run("judge", path, "--human", "human", "--judge", "judge", "--id", "id")
    assert code == 0
    assert abs(number_after("TPR (judge Pass | gold Pass):", out) - 2 / 3) < 0.001
    assert number_after("TNR (judge Fail | gold Fail):", out) == 0.5
    assert "false Pass (judge Pass, gold Fail): 1: t4" in out
    assert "false Fail (judge Fail, gold Pass): 1: t2" in out


def test_rate_recovers_the_true_rate_from_a_biased_judge(tmp_path):
    # Judge with TPR 0.9 and TNR 0.8 on a test split of 50 Pass and 50 Fail.
    test = [["Pass", "Pass"]] * 45 + [["Pass", "Fail"]] * 5 + [["Fail", "Fail"]] * 40 + [["Fail", "Pass"]] * 10
    test_path = write_csv(tmp_path / "test.csv", ["human", "judge"], test)
    # True rate 0.8 gives a raw rate of 0.8 * 0.9 + 0.2 * 0.2 = 0.76.
    batch_path = write_csv(tmp_path / "batch.csv", ["pred"], [["Pass"]] * 760 + [["Fail"]] * 240)
    code, out = run("rate", "--test", test_path, "--human", "human", "--judge", "judge",
                    "--batch", batch_path, "--pred", "pred", "--threshold", "0.7", "--boot", "2000")
    assert code == 0
    assert number_after("raw pass rate", out) == 0.76
    assert abs(number_after("corrected pass rate:", out) - 0.8) < 0.001
    low, high = map(float, re.search(r"\[([0-9.]+), ([0-9.]+)\]", out).groups())
    assert low < 0.8 < high
    assert "meets the threshold even at the lower bound" in out


def test_rate_refuses_a_judge_near_chance(tmp_path):
    test = [["Pass", "Pass"], ["Pass", "Fail"], ["Fail", "Pass"], ["Fail", "Fail"]]
    test_path = write_csv(tmp_path / "test.csv", ["human", "judge"], test)
    batch_path = write_csv(tmp_path / "batch.csv", ["pred"], [["Pass"], ["Fail"]])
    code, out = run("rate", "--test", test_path, "--human", "human", "--judge", "judge",
                    "--batch", batch_path, "--pred", "pred")
    assert code == 1
    assert "unusable" in out


def test_rate_rejects_unknown_labels(tmp_path):
    test_path = write_csv(tmp_path / "test.csv", ["human", "judge"], [["Pass", "maybe"]])
    batch_path = write_csv(tmp_path / "batch.csv", ["pred"], [["Pass"]])
    code, out = run("rate", "--test", test_path, "--human", "human", "--judge", "judge",
                    "--batch", batch_path, "--pred", "pred")
    assert code == 2
    assert "'maybe' is not a Pass/Fail label" in out


def test_cascade_finds_the_lowest_threshold_meeting_the_target(tmp_path):
    rows = [[0.99, 1], [0.95, 1], [0.9, 1], [0.8, 1], [0.7, 0], [0.6, 1], [0.5, 0], [0.4, 0]]
    path = write_csv(tmp_path / "cascade.csv", ["conf", "match"], rows)
    code, out = run("cascade", path, "--confidence", "conf", "--match", "match", "--target", "0.8")
    assert code == 0
    # Cumulative match rates: 1, 1, 1, 1, 0.8, 0.83, 0.71, 0.625: the last at or above 0.8 is at 0.6.
    assert "threshold: confidence >= 0.6" in out
    assert "proxy handles 6 of 8" in out


def test_cascade_routes_everything_to_the_oracle_when_confidence_is_useless(tmp_path):
    rows = [[0.9, 0], [0.8, 1], [0.7, 0]]
    path = write_csv(tmp_path / "cascade.csv", ["conf", "match"], rows)
    code, out = run("cascade", path, "--confidence", "conf", "--match", "match", "--target", "0.95")
    assert code == 0
    assert "route everything to the oracle" in out


def test_cascade_keeps_tied_confidences_together(tmp_path):
    rows = [[0.9, 1], [0.9, 0], [0.5, 1]]
    path = write_csv(tmp_path / "cascade.csv", ["conf", "match"], rows)
    code, out = run("cascade", path, "--confidence", "conf", "--match", "match", "--target", "0.9")
    assert code == 0
    assert "route everything to the oracle" in out
