# DMRST Parser Predictions

Place DMRST JSON prediction files here. Expected format — a JSON object keyed by document ID:

```json
{
  "doc_id": {
    "tree_topdown": ["(1:Nucleus=Joint:2,3:Nucleus=Joint:4) ..."],
    "tokens":       ["▁token1", "▁token2", ...],
    "segments":     [0, 4, 9, ...],
    "label":        "jje",
    "mermaid":      "flowchart TD\n\t..."
  }
}
```
