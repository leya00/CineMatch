# CineMatch experiment log

The original Colab notebooks and their saved outputs are in `notebooks/original/`. Preserve these copies. Run future reproductions in a separate output directory to avoid replacing historical files.

| Notebook | Purpose | Evidence |
| --- | --- | --- |
| 01_redial_exploration | Explore ReDial and mapping coverage | Embedded outputs include official test label summaries. Keep this exploration separate from model selection. |
| 02_recommender_baselines | Compare popularity and raw co-occurrence | Embedded outputs and frozen v1 inputs |
| 03_cosine_validation | Compare cosine and shrinkage against co-occurrence | validation_model_results.csv and paired_bootstrap_results.csv |
| 04_genre_hybrid_validation | Test whether genre improves relevance | hybrid_validation_results.csv and hybrid_bootstrap_results.csv |

## Frozen inputs

Use `outputs/v0_3_500/daat/` exactly as spelled. It contains train_data.jsonl, final_matches.csv, split.csv, catalogue.csv and manifest.json. The other mapping in outputs/ has a different checksum. Preserve the saved split and all 421 eligible validation examples. Fit on 1,612 examples and rank the same 394 candidates. Keep official test data out of model selection.

## Validation findings

The four CSV reports above live in `reports/experiment_v1/`. This directory also contains movie_metadata.csv and metadata_manifest.json. Use this Wikidata P136 snapshot for reproduction. It covers 393 of 394 catalogue movies.

| Model | Recall@10 | NDCG@10 |
| --- | ---: | ---: |
| Popularity | 0.1589 | 0.0940 |
| Raw co-occurrence | 0.2696 | 0.1769 |
| Cosine | 0.2326 | 0.1299 |
| Cosine with shrinkage | 0.2427 | 0.1509 |
| Genre only | 0.1853 | 0.1020 |
| Genre hybrid | 0.2700 | 0.1734 |

The genre hybrid used content weight 0.25 and reciprocal rank fusion constant 60. Both paired 95% intervals for hybrid minus co-occurrence include zero. Keep raw co-occurrence as the relevance reference. These saved results leave relevance non-inferiority and the novelty and diversity question open.