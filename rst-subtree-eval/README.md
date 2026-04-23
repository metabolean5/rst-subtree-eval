# RST Subtree Evaluation

Evaluate an RST parser's ability to detect **Joint-Joint-Evaluation (JJE)** subtrees — a specific 3-node RST structural pattern used in discourse analysis of evaluative language.

## What it does

Given gold-labelled documents and predicted RST trees from a parser, the pipeline:

1. Parses the predicted tree into an `RSTTree` object
2. Extracts all *triforms* — 3-node subtrees — using two traversal strategies:
   - **sibling triforms**: left-child / parent / right-child
   - **left-grandparent triforms**: left-child / parent / grandparent (captures JJE)
3. Checks whether any extracted triform matches the gold JJE pattern by EDU content overlap
4. Reports precision / recall / F1 (`jje` vs `not jje`)

## Supported parsers

| Parser | Format | Description |
|--------|--------|-------------|
| `bu`   | `.dis` + `.edus` files | Bottom-up RST parser |
| `dmrst`| `.json` file | Top-down DMRST parser |

## Setup

```bash
pip install -r requirements.txt
```

## Usage

**BU parser:**
```bash
# Step 1 (if .edus files are missing): extract EDUs from .dis files
python extract_edus.py --dir predictions/bu

# Step 2: evaluate
python evaluate.py \
    --parser bu \
    --predictions predictions/bu \
    --labels data/test_labels.csv
```

**DMRST parser:**
```bash
python evaluate.py \
    --parser dmrst \
    --predictions predictions/dmrst/predictions.json \
    --labels data/test_labels.csv
```

**Filter to a single corpus subset** (`socc`, `blm`, or `auspol`):
```bash
python evaluate.py --parser bu --predictions predictions/bu \
    --labels data/test_labels.csv --corpus auspol
```

**Save per-document results:**
```bash
python evaluate.py --parser bu --predictions predictions/bu \
    --labels data/test_labels.csv --output results.csv
```

## Repository structure

```
rst-subtree-eval/
├── rst_tree.py        # RSTNode / RSTTree classes and tree builders
├── evaluate.py        # Main evaluation script
├── extract_edus.py    # Utility: extract EDUs from BU .dis files
├── requirements.txt
├── data/
│   ├── README.md      # Expected CSV format
│   └── test_labels.csv
└── predictions/
    ├── bu/            # BU parser .dis / .edus files
    └── dmrst/         # DMRST JSON predictions
```

## Corpus subsets

The test set covers three English news corpora:

| Corpus | Test IDs  |
|--------|-----------|
| SOCC   | 0 – 120   |
| BLM    | 121 – 240 |
| AusPol | 241+      |
