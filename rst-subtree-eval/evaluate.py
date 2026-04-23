"""
Evaluate an RST parser's ability to detect Joint-Joint-Evaluation (JJE) subtrees.

Given a set of gold-labelled documents and a parser's predicted trees, the script
checks whether each predicted tree contains a JJE triform that matches the gold
JJE subtree, then outputs a classification report (jje / not jje).

Usage
-----
BU parser predictions:
    python evaluate.py --parser bu --predictions predictions/bu --labels data/test_labels.csv

DMRST parser predictions:
    python evaluate.py --parser dmrst --predictions predictions/dmrst/predictions.json --labels data/test_labels.csv

Optional corpus filter (socc / blm / auspol):
    python evaluate.py --parser bu --predictions predictions/bu --labels data/test_labels.csv --corpus auspol
"""

import argparse
import json
import os

import pandas as pd
from sklearn.metrics import classification_report

from rst_tree import build_tree_from_budis, build_tree_from_constituency

CORPUS_RANGES = {
    "socc":   (0, 120),
    "blm":    (121, 240),
    "auspol": (241, None),
}


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_bu_predictions(directory):
    """Load all (.dis, .edus) pairs from a directory."""
    data = {}
    for filename in os.listdir(directory):
        if not filename.endswith(".dis"):
            continue
        base = os.path.splitext(filename)[0]
        dis_path = os.path.join(directory, filename)
        edus_path = os.path.join(directory, f"{base}.edus")
        with open(dis_path, encoding="utf-8") as f:
            dis_content = f.read()
        edus = []
        if os.path.exists(edus_path):
            with open(edus_path, encoding="utf-8") as f:
                edus = [line.strip() for line in f if line.strip()]
        data[base] = {"dis_content": dis_content, "edus_list": edus}
    return data


def load_dmrst_predictions(json_path):
    with open(json_path, encoding="utf-8") as f:
        return json.load(f)


def load_labels(csv_path):
    df = pd.read_csv(csv_path)
    return df.set_index("test_id").to_dict(orient="index")


# ---------------------------------------------------------------------------
# JJE detection
# ---------------------------------------------------------------------------

def find_jje_triforms(triforms):
    return [
        tf["tree_code"]
        for tf in triforms.values()
        if tf["triform_type"] == "Joint Joint Evaluation"
    ]


def match_jje(gold_tree_code, predicted_jjes):
    """
    Return True if any predicted JJE subtree overlaps the gold tree by EDU content.
    Compares the last 4 EDU bracket tokens of each tree code.
    """
    def last_edus(tree_code, n=4):
        parts = tree_code.split("[")
        return [p.split("]")[0] for p in parts[-n:]]

    gold_edus = last_edus(gold_tree_code)
    for jje in predicted_jjes:
        if len(jje.split("[")) > 7:
            continue
        pred_edus = last_edus(jje)
        if any(g in p or p in g for g in gold_edus for p in pred_edus):
            return True
    return False


# ---------------------------------------------------------------------------
# Per-parser evaluation loops
# ---------------------------------------------------------------------------

def _in_corpus_range(test_num, corpus):
    if corpus is None:
        return True
    lo, hi = CORPUS_RANGES[corpus]
    if hi is None:
        return test_num >= lo
    return lo <= test_num <= hi


def evaluate_bu(predictions, labels, corpus):
    rows, gold_labels, pred_labels = [], [], []

    for file_key, data in predictions.items():
        # Derive the test_id used in the labels CSV
        clean_key = file_key.replace("coling_blm", "").replace("coling_socc", "").replace("coling_auspol", "")
        test_id = clean_key.lstrip("_").split(".rs3")[0]

        if test_id not in labels:
            continue

        test_num_str = file_key.split("_")[3].replace(".rs3", "")
        if not test_num_str.isdigit() or not _in_corpus_range(int(test_num_str), corpus):
            continue

        gold_label = labels[test_id]["label"]
        gold_tree = labels[test_id]["mermaid"]

        _, triforms, full_tree_code = build_tree_from_budis(data["dis_content"], data["edus_list"])
        jjes = find_jje_triforms(triforms)
        pred_label = "jje" if jjes and match_jje(gold_tree, jjes) else "not jje"

        rows.append({
            "test_id": test_id,
            "gold_tree": gold_tree,
            "predicted_tree": full_tree_code,
            "gold_label": gold_label,
            "predicted_label": pred_label,
        })
        gold_labels.append(gold_label)
        pred_labels.append(pred_label)

    return pd.DataFrame(rows), gold_labels, pred_labels


def evaluate_dmrst(predictions, labels, corpus):
    rows, gold_labels, pred_labels = [], [], []

    for doc, data in predictions.items():
        test_num_str = doc.split("_")[2]
        if not test_num_str.isdigit() or not _in_corpus_range(int(test_num_str), corpus):
            continue

        gold_label = data["label"]
        gold_tree = data["mermaid"]
        tree_topdown = data["tree_topdown"][0]
        tokens = data["tokens"]
        segments = data["segments"]

        _, triforms, full_tree_code = build_tree_from_constituency(tree_topdown, tokens, segments)
        jjes = find_jje_triforms(triforms)
        pred_label = "jje" if jjes and match_jje(gold_tree, jjes) else "not jje"

        rows.append({
            "test_id": doc,
            "gold_tree": gold_tree,
            "predicted_tree": full_tree_code,
            "gold_label": gold_label,
            "predicted_label": pred_label,
        })
        gold_labels.append(gold_label)
        pred_labels.append(pred_label)

    return pd.DataFrame(rows), gold_labels, pred_labels


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Evaluate RST parser JJE subtree detection.")
    parser.add_argument("--parser", choices=["bu", "dmrst"], required=True,
                        help="Parser type: 'bu' (bottom-up) or 'dmrst' (top-down)")
    parser.add_argument("--predictions", required=True,
                        help="Path to predictions: directory for BU, JSON file for DMRST")
    parser.add_argument("--labels", default="data/test_labels.csv",
                        help="CSV with gold labels (default: data/test_labels.csv)")
    parser.add_argument("--corpus", choices=list(CORPUS_RANGES.keys()), default=None,
                        help="Restrict evaluation to a single corpus subset")
    parser.add_argument("--output", default=None,
                        help="Optional CSV path to save per-document results")
    args = parser.parse_args()

    labels = load_labels(args.labels)

    if args.parser == "bu":
        predictions = load_bu_predictions(args.predictions)
        df, gold_labels, pred_labels = evaluate_bu(predictions, labels, args.corpus)
    else:
        predictions = load_dmrst_predictions(args.predictions)
        df, gold_labels, pred_labels = evaluate_dmrst(predictions, labels, args.corpus)

    if not gold_labels:
        print("No matching documents found. Check --predictions path and --corpus filter.")
        return

    print(classification_report(gold_labels, pred_labels))

    if args.output:
        df.to_csv(args.output, index=False)
        print(f"Results saved to {args.output}")


if __name__ == "__main__":
    main()
