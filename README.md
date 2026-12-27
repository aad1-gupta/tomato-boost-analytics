# Tomato Boost analytics
    pip install duckdb pandas numpy statsmodels
    python build.py data/          # star schema + tests
    python analysis/run_questions.py
    python analysis/incrementality.py
    python analysis/run_rootcause.py
Docs: docs/DECISIONS.md, docs/ANSWERS.md, docs/FINDINGS.md, docs/data_dictionary.md, semantic/metrics.yaml

Status: M1-M4 done. M5 dashboards, M6 AI analyst and M7 readout are not built yet.

## Run
    export GEMINI_API_KEY=...      # free, from aistudio.google.com (or ANTHROPIC_API_KEY)
    DATA_DIR=data uvicorn app:app --port 8000
    python tests/eval_questions.py http://localhost:8000

The repo holds cleaned parquet files in clean/ (about 15 MB). On first start the app builds boost.duckdb from them with load_clean.py.
To rebuild from the raw CSVs instead, put them in data/ and run python build.py data
