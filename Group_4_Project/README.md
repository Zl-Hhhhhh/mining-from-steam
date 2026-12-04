# Group 4 | AIAA 3111 Data Mining

**Behind the Steam Thumbs-Up: Multilingual Topic Mining, Cross-Language Comparisons, and Recommendation Analysis Across 50 PC Games**

| Item | Contents |
| --- | --- |
| [Report.pdf](Report.pdf) | Final course report, including disclosures, references, and appendices. |
| [src/](src/) | Python entry points in `scripts/`, analysis configurations in `config/`, tests, review tools, and dependency locks. |
| [Data/](Data/) | The complete frozen Steam dataset, prepared inputs, cached embeddings, and reference outputs. See the [data instructions](Data/INSTRUCTIONS.md). |

## 1. Install the analysis environment and extract the data

Use Windows x64, PowerShell, and Python 3.13. Start in `Group_4_Project`, after extracting the submission ZIP if applicable. The following commands use the Python launcher. If it is unavailable, use the command for your installed Python 3.13 interpreter in place of `py -3.13`.

```powershell
Set-Location src
py -3.13 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements.txt
& $python -m pip check
& $python -B -m zipfile -e ..\Data\frozen-data.zip .
$env:PYTHONUTF8 = '1'
```

Extract once into `src/` so that `data/`, `output/`, `scripts/`, and `config/` are siblings. Allow about 600 MB for the extracted data plus space for dependencies and new outputs. Installing dependencies requires internet access. The frozen-data runs use the included inputs and BGE-M3 vectors on CPU without Steam credentials or model downloads.

`requirements.txt` pins everything needed for data collection, cleaning, and RQ1–RQ5 with the bundled caches. Archived notes may refer to `requirements-analysis.txt`, an earlier alias for `requirements.txt`. The optional `requirements-embedding-lock.txt` supports BGE-M3 encoding and encoder tests.

## 2. Verify the data and caches

Run from `src/` in the same PowerShell session. The audit writes fresh files under `output/repro-audit/`. On this snapshot, `verify_data.py` writes all four output files and exits with code `1`, matching the archived audit. The 263 flagged entries cover short, duplicate, or empty review text and four Simplified Chinese sampling shortfalls. The cleaning stage reconciles these findings with the audit table.

```powershell
& $python -B scripts/verify_data.py --freeze-manifest data/freeze_20261101/freeze_manifest.json --output-json output/repro-audit/verification.json --output-csv output/repro-audit/verification.csv --quality-json output/repro-audit/quality_table.json --quality-csv output/repro-audit/quality_table.csv
& $python -B scripts/embedding_bge.py verify
& $python -B scripts/embedding_bge_sentences.py verify
```

The archive also contains the prepared cleaning cohorts and game metadata used in the report. To regenerate these preprocessing outputs for inspection, use separate destinations. The RQ commands below read the original frozen inputs after extraction.

```powershell
& $python -B scripts/clean_reviews.py --freeze-manifest data/freeze_20261101/freeze_manifest.json --quality-table data/quality_table.csv --output-dir data/cleaned/repro
& $python -B scripts/build_metadata.py --freeze-manifest data/freeze_20261101/freeze_manifest.json --quality-table data/quality_table.csv --clean-master data/cleaned/repro/clean_master.csv --cleaning-summary data/cleaned/repro/cleaning_summary.json --output-dir data/metadata/repro --docs-output output/repro-audit/data-dictionary.md
```

## 3. Reproduce the report analyses

Run from `src/` using the structured topic package `topics-v1-structured-exploratory-20261125`. The primary specification uses the `all` topic weights. The scripts also write sensitivity results, including the `fit` comparison. Use fresh output directories on subsequent runs.

```powershell
$v = 'topics-v1-structured-exploratory-20261125'
& $python -B scripts/analyze_rq1.py --topic-package "output/topic_selection/$v" --primary-scope all --output output/rq1/repro
& $python -B scripts/analyze_rq2_rq4.py --topic-version $v --output output/rq2_rq4/repro
& $python -B scripts/analyze_rq3.py --config config/rq3_structured_exploratory.json --output output/rq3/repro
& $python -B scripts/analyze_rq3.py --config config/rq3_structured_exploratory.json --output output/rq3/repro --verify-output
& $python -B scripts/analyze_rq5.py --topic-version $v --output output/rq5/repro
```

| Report analysis | Where to find the results under `src/output/` |
| --- | --- |
| RQ1, topic distribution | `rq1/repro/` contains overall shares, breakdowns, figures, and sensitivity tables. |
| RQ2, topics and recommendation | `rq2_rq4/repro/rq2_models.csv` and `rq2_topic_odds.png`. |
| RQ3, cross-language comparisons | `rq3/repro/paired_estimates.csv`, `interaction_effects.csv`, and `report.html`. |
| RQ4, playtime and topic emphasis | `rq2_rq4/repro/rq4_models.csv`, `rq4_groups.csv`, and `rq4_playtime_groups.png`. |
| RQ5, feasibility and post-review prediction | `rq5/repro/feasibility_summary.csv`, `model_comparison.csv`, and `topic_ablation.csv`. |

The corresponding version-named folders contain the original reference outputs. Compare result tables by their estimates and denominators. Run timestamps, generated paths, and limited numerical precision can vary across environments.

## 4. Optional topic-model and encoder workflows

The archived NMF baseline is under `output/baseline_nmf/freeze_20261101_aspect_v2/`. To retrain it, copy `config/nmf_baseline_aspect.json`, set `output` in the new config to a fresh path, and pass the new config to `scripts/nmf_baseline.py --config`. To rerun clustering from the cached BGE-M3 vectors, use the analysis environment.

```powershell
& $python -B scripts/embedding_bge.py cluster --output output/clustering-bge/repro
& $python -B scripts/cluster_bge_sentences.py --output output/topic_selection/sentence-clustering-repro
```

The [human review record](src/docs/review/README.md) and [codebook](src/docs/review/CODEBOOK.md) document the annotation and adjudication artifacts. Field definitions are in `data/metadata/freeze_20261101/data_dictionary.csv` after extraction.

If you need the optional encoder environment, use Python 3.12 and install the pinned CPU PyTorch wheel first.

```powershell
py -3.12 -m venv .venv-topic
$encoderPython = '.\.venv-topic\Scripts\python.exe'
& $encoderPython -m pip install --no-deps --index-url https://download.pytorch.org/whl/cpu 'torch==2.15.0+cpu'
& $encoderPython -m pip install -r requirements-embedding-lock.txt
```

The review and fragment encoder entry points are `scripts/embedding_bge.py` and `scripts/embedding_bge_sentences.py`. Both configurations pin `BAAI/bge-m3` at revision `5617a9f61b028005a4858fdac845db406aefb181`. For a fresh encoding run, use a separate working copy and a fresh cache destination. The review encoder's `download` action populates the pinned model cache, then `encode --offline` uses the local snapshot. The fragment encoder's `encode --model-snapshot <directory>` uses the same downloaded snapshot. Each script has `--help` for its arguments.

## 5. Optional source tests

The analysis environment covers the collection, cleaning, and statistical tests. Run them with the following PowerShell command. The sentence encoder tests also need the packages in `requirements-embedding-lock.txt`, including CPU PyTorch and `filelock`.

```powershell
Get-ChildItem tests/test_*.py | Where-Object Name -ne 'test_embedding_bge_sentences.py' | ForEach-Object {
    & $python -B -m unittest discover -s tests -p $_.Name
    if ($LASTEXITCODE -ne 0) { throw "Test failed: $($_.Name)" }
}
```

With the encoding environment installed as documented, run the sentence encoder tests from `src/`.

```powershell
& $encoderPython -B -m unittest discover -s tests -p test_embedding_bge_sentences.py
```
