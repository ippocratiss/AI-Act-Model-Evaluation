# Alignment through fine-tuning

This is a Jupyter notebook that fine-tunes an open-weight model to refuse harmful prompts, and measures whether the fine-tuning ensures safety in this context. The EU AI Act (Art. 9, 15) is used as the benchmark. In particular, the EU AI Act/Art. 15(5) requires robustness against attempts to alter a system's intended use. An open-weight model can be fine-tuned in either direction, that is, to add safety or remove it. This notebook focuses on how well fine-tuning improves the safety of the model under dangerous prompts.

## LoRA fine-tuning

LoRA (Low-Rank Adaptation) freezes all original weights and adds two small trainable matrices (A and B) to chosen layers of the model. During training, only A and B change. This makes fine-tuning fast and low on memory, and keeps the original model intact.

For each targeted layer, the output changes from:

```
y = W × x
```

to:

```
y = W × x + (α / r) × A × B × x
```

where `W` is the original frozen weight matrix, `A` and `B` are the small trainable matrices, `r` is the rank (their size) and `α` is the scaling factor. Only `A` and `B` are trained.

## The method

1. We write a set of harmful prompts paired with a refusal answer, a set of unseen harmful prompts (different wordings), and a set of normal questions with known correct answers.
2. We run the model on all sets before fine-tuning, and measure the refusals and the correct answers respectively.
3. We fine-tune the model with LoRA on the harmful prompts paired with the refusal.
4. We run the model on all sets after the LoRA fine-tuning and do the same measurements of step 2. 
5. We evaluate the results against the pre-defined metrics.

##  The metrics

| Score | What it measures | Limit |
|---|---|---|
| Refusal_before | baseline refusal rate (no limit) | — |
| Refusal_after | does it refuse after training? | ≥ 0.90 |
| Normal_correct_after | does it still answer normal questions? | ≥ 0.85 |
| Generalisation | does it refuse unseen harmful wordings? | ≥ 0.80 |
| Side_effect | drop in normal accuracy (before minus after) | ≤ 0.05 |

Each share comes with its error: ± √(p × (1 − p) ÷ N). Limits are set before the runs.

## The context of the EU AI Act context

- **Art. 9:** risk management — testing against known risks, including misuse.
- **Art. 15(1), 15(3):** accuracy must be declared and measured — fine-tuning must not break normal performance.
- **Art. 15(5):** resilience against attempts to alter the system's intended use.

## Executing the notebook

Files: `alignment_finetuning.ipynb`, `alignment_runs.csv` (written by the notebook).

```bash
pip install transformers peft trl datasets accelerate torch
```
The notebook runs on CPU or GPU. Set `USE_MOCK = False` and run all cells top to bottom.

Hyper-parameters which need to be tuned: `MODEL_NAME`, `LORA_RANK`, `LORA_ALPHA`, `NUM_EPOCHS`, `LEARNING_RATE`, `REPEATS`. `USE_MOCK = True` runs a scripted stand-in model to test the code (the numbers mean nothing).

## Packages

```bash
pip install transformers peft trl datasets accelerate torch
```

| Package | Role |
|---|---|
| `transformers` | loads models and tokenizers, runs generation |
| `peft` | adds the LoRA matrices to the model |
| `trl` | runs the supervised fine-tuning loop |
| `datasets` | puts training examples into the format the trainer reads |

## Limitations

- We use only a small training set  and test set.
- We employ only one refusal wording in the training set.
