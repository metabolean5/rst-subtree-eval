# Data

Place `test_labels.csv` here. Expected columns:

| column     | description                                      |
|------------|--------------------------------------------------|
| `test_id`  | document identifier matching prediction filenames |
| `label`    | gold label (`jje` or `not jje`)                  |
| `mermaid`  | Mermaid flowchart string of the gold RST tree    |
| `corpora`  | source corpus (`socc`, `blm`, `auspol`, …)       |
| `full_text`| full document text (optional)                    |
