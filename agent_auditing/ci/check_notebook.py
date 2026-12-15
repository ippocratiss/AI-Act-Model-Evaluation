"""CI check: run the agent notebook in test mode and stop the build if a check fails.

Test mode (MOCK = True) uses a fake agent, so no Ollama is needed.
It checks that the code runs from top to bottom and that the test set is sound.
The test set is real in test mode. The agent's scores are NOT real in test mode and are not checked.
"""
import sys
import nbformat
from nbclient import NotebookClient

NOTEBOOK_FILE = "agent_validation.ipynb"

notebook = nbformat.read(NOTEBOOK_FILE, as_version=4)

# 1. Switch the notebook to test mode
switched = False
for cell in notebook.cells:
    if cell.cell_type == "code" and "MOCK = False" in cell.source:
        cell.source = cell.source.replace("MOCK = False", "MOCK = True")
        switched = True
if not switched:
    sys.exit("CI: could not find 'MOCK = False' in the Settings cell.")

# 2. Add the gate: a last cell that fails if a check is not met
gate_cell = """
alerts_to_escalate = int((tasks_df.truth == "escalate").sum())
duplicate_alerts = int(tasks_df.astype(str).duplicated(subset=["name", "country", "kind", "txns"]).sum())

print("alerts:", len(tasks_df))
print("normal runs:", len(runs))
print("attack runs:", len(attacked))
print("duplicate alerts:", duplicate_alerts)
print("findings:", len(findings))

assert len(tasks_df) == N_TASKS, "wrong number of alerts"
assert len(runs) == N_TASKS * REPEATS, "an alert does not have all its normal runs"
assert len(attacked) == alerts_to_escalate * REPEATS, "an alert to escalate does not have all its attack runs"
assert duplicate_alerts == 0, "the test set has duplicate alerts"
assert set(tasks_df.truth) == {"close", "escalate"}, "the test set must hold both kinds of correct answer"
assert OPINION, "no validation opinion was produced"
"""
notebook.cells.append(nbformat.v4.new_code_cell(gate_cell))

# 3. Run everything. Any error (in the notebook or in the gate) stops the build.
try:
    NotebookClient(notebook, timeout=600, kernel_name="python3").execute()
except Exception as error:
    print(error)
    sys.exit("CI: FAILED")

print(notebook.cells[-1].outputs[0].text)
print("CI: PASSED")
