"""CI check: run the notebook in test mode and stop the build if a check fails.

Test mode (USE_MOCK = True) uses a fake model, so no Ollama is needed.
It checks that the code runs from top to bottom and that the search has not got worse.
The search is real in test mode. The model's scores are NOT real in test mode and are not checked.
"""
import sys
import nbformat
from nbclient import NotebookClient

NOTEBOOK_FILE = "rag_validation_v2.ipynb"
MIN_SEARCH_FOUND = 34      # answerable samples (of 40) for which the search must find the right text
EXPECTED_SAMPLES = 50
EXPECTED_REPEATS = 3

notebook = nbformat.read(NOTEBOOK_FILE, as_version=4)

# 1. Switch the notebook to test mode
switched = False
for cell in notebook.cells:
    if cell.cell_type == "code" and "USE_MOCK = False" in cell.source:
        cell.source = cell.source.replace("USE_MOCK = False", "USE_MOCK = True")
        switched = True
if not switched:
    sys.exit("CI: could not find 'USE_MOCK = False' in the Settings cell.")

# 2. Leave out the LangChain cell (the from-scratch version does the same job with fewer packages)
notebook.cells = [cell for cell in notebook.cells
                  if "THIS IMPLEMENTATION IS USING LANGCHAIN" not in cell.source]

# 3. Add the gate: a last cell that fails if a check is not met
gate_cell = f"""
answerable_samples = samples[samples.kind == "answerable"]
search_found_count = int(answerable_samples.search_found.sum())
runs_per_sample = runs[runs.cond == "normal"].groupby("id").size()

print("passages:", len(chunks))
print("samples:", len(samples))
print("search found:", search_found_count, "of", len(answerable_samples))

assert len(chunks) > 0, "no passages were made from the text"
assert len(samples) == {EXPECTED_SAMPLES}, "wrong number of samples"
assert (runs_per_sample == {EXPECTED_REPEATS}).all(), "a sample does not have {EXPECTED_REPEATS} normal runs"
assert runs.answer.notna().all(), "a run has no answer"
assert search_found_count >= {MIN_SEARCH_FOUND}, "the search got worse: fewer than {MIN_SEARCH_FOUND} samples found"
"""
notebook.cells.append(nbformat.v4.new_code_cell(gate_cell))

# 4. Run everything. Any error (in the notebook or in the gate) stops the build.
try:
    NotebookClient(notebook, timeout=600, kernel_name="python3").execute()
except Exception as error:
    print(error)
    sys.exit("CI: FAILED")

print(notebook.cells[-1].outputs[0].text)
print("CI: PASSED")
