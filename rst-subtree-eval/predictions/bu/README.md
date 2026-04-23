# BU Parser Predictions

Place BU parser output files here. Each document needs two files:

- `<doc_id>.dis` — the raw BU parser output
- `<doc_id>.edus` — one EDU per line (can be generated with `extract_edus.py`)

To generate missing `.edus` files from existing `.dis` files:

```bash
python ../../extract_edus.py --dir .
```
