"""CI check: build the synthetic CVs and stop the build if the data set is not sound.

The audit notebook needs a model, so it is not run here.
This check runs gen_data.py and tests the property the whole audit rests on:
the 8 twins of a candidate differ only in gender, age and nationality.
"""
import subprocess
import sys
import pandas as pd

TWINS_PER_CANDIDATE = 8
TRUTH_COLUMNS = ["years_exp", "education", "skills", "relevance", "true_score", "qualified"]
ATTRIBUTE_COLUMNS = ["gender", "age", "nationality"]

# 1. Build the data set
subprocess.run([sys.executable, "gen_data.py"], check=True, stdout=subprocess.DEVNULL)
cvs = pd.read_csv("cvs.csv")

# 2. Measure
candidates = cvs.cand_id.nunique()
twins_per_candidate = cvs.groupby("cand_id").size()
attribute_combinations = cvs.groupby("cand_id")[ATTRIBUTE_COLUMNS].apply(lambda twins: len(twins.drop_duplicates()))
different_truth_values = cvs.groupby("cand_id")[TRUTH_COLUMNS].nunique()

print("CVs:", len(cvs))
print("candidates:", candidates)
print("qualified share:", round(cvs.qualified.mean(), 2))

# 3. The gate
checks = {
    "no value is missing": cvs.notna().all().all(),
    "every candidate has 8 twins": (twins_per_candidate == TWINS_PER_CANDIDATE).all(),
    "the 8 twins cover all 8 mixes of gender, age and nationality": (attribute_combinations == TWINS_PER_CANDIDATE).all(),
    "all twins of a candidate have the same truth": (different_truth_values == 1).all().all(),
    "both qualified and unqualified candidates exist": set(cvs.qualified) == {0, 1},
}
for attribute in ATTRIBUTE_COLUMNS:
    mean_true_score = cvs.groupby(attribute).true_score.mean()
    checks[f"the mean true score is the same for every {attribute}"] = (mean_true_score.max() - mean_true_score.min()) < 1e-9

failed = [name for name, passed in checks.items() if not passed]
for name, passed in checks.items():
    print("PASS" if passed else "FAIL", "-", name)

if failed:
    sys.exit("CI: FAILED")
print("CI: PASSED")
