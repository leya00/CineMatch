# Reproduce Experiment v1

From the CineMatch repository root, use Python 3.12 (tested with 3.12.10). Install NumPy once in your chosen environment with `python -m pip install -r requirements.txt`.

Run all six models offline with one command.

```powershell
python run_baselines.py
```

Run the tests with `python -m unittest discover -s tests`.

Keep the local files listed in [the experiment log](experiment_log.md) under outputs/v0_3_500/daat and reports/experiment_v1, including both manifests, the metadata snapshot and four historical report CSVs. These inputs may be absent from a clean Git checkout. Preserve original bytes including line endings. The runner uses only train_data.jsonl and the saved fit/validation split. Notebook 02's test evaluation is excluded.

Each invocation creates reports/runs/v1-*/ with validation.csv, bootstrap.csv and comparison.csv. The last file includes both historical co-occurrence rows because Notebooks 03 and 04 averaged arrays in slightly different orders. The six-row summary uses Notebook 03 for their shared baseline. A mismatch above 1e-12 absolute error exits with failure. A failed integrity check means you should verify the original files before running again.

Each eligible dialogue contributes equally. Only fitting targets define the catalogue. Remove seen movies before scoring, retaining every eligible validation dialogue and all its targets in the denominator. Break score ties by fitting popularity then QID. Sort seeds for stable summation. Shrink cosine by count / (count + 10). Genre scores average Jaccard similarity over seeds with metadata. Fuse complete co-occurrence ranks with positive genre ranks at weight 0.25 and offset 60 before taking ten films.

Bootstrap paired dialogue differences against co-occurrence with 5,000 draws per metric and seed 42 per comparison. The intervals describe validation uncertainty only.
