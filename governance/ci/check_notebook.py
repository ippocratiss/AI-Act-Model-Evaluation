"""CI check: run the risk-register notebook and stop the build if a check fails.

The notebook needs no model. It checks that the code runs from top to bottom
and that the risk register is consistent with its own scoring rule.
"""
import sys
import nbformat
from nbclient import NotebookClient

NOTEBOOK_FILE = "risk_register.ipynb"

notebook = nbformat.read(NOTEBOOK_FILE, as_version=4)

# 1. Add the gate: a last cell that fails if a check is not met
gate_cell = """
import os

def rating_from_score(score):
    return "High" if score >= 6 else "Medium" if score >= 3 else "Low"

expected_rating = register.Score.apply(rating_from_score)

print("risks:", len(register))
print("oversight checks:", len(oversight))

assert len(register) > 0, "the risk register is empty"
assert len(oversight) > 0, "the oversight checklist is empty"
assert (register.Score == register.Likelihood * register.Impact).all(), "a score is not likelihood x impact"
assert (register.Rating == expected_rating).all(), "a rating does not match its score"
assert register.Score.is_monotonic_decreasing, "the register is not sorted by score"
for saved_file in ["risk_register.csv", "oversight_checklist.csv", "risk_register.md"]:
    assert os.path.exists(saved_file), saved_file + " was not written"
"""
notebook.cells.append(nbformat.v4.new_code_cell(gate_cell))

# 2. Run everything. Any error (in the notebook or in the gate) stops the build.
try:
    NotebookClient(notebook, timeout=600, kernel_name="python3").execute()
except Exception as error:
    print(error)
    sys.exit("CI: FAILED")

print(notebook.cells[-1].outputs[0].text)
print("CI: PASSED")
