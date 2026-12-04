# Frozen Steam data and preparation

The full historical dataset for the report is included in `frozen-data.zip`. From `Group_4_Project/src`, use Python 3.13 to extract it into the current directory.

```powershell
py -3.13 -B -m zipfile -e ..\Data\frozen-data.zip .
```

Use the Python executable from the [submission README](../README.md) if you have already created the environment. The archive's `data/` and `output/` paths are relative to `src/`. The companion `SHA256SUMS.txt` records the ZIP checksum, which can be inspected with `Get-FileHash ..\Data\frozen-data.zip -Algorithm SHA256`.

## Contents and provenance

| Extracted path under `src/` | Contents |
| --- | --- |
| `data/steam/` | The frozen per-game Steam snapshots, including original paginated responses, normalized review exports, store metadata, and collection manifests. |
| `data/freeze_20261101/` | The freeze manifest, per-file SHA-256 list, and manifest checksums for the 50-game dataset. The target review window was May 2 to November 1, 2026, UTC. |
| `data/cleaned/freeze_20261101/` | The complete 19,486-review master table, 13,149-review topic fitting cohort, 19,395-review association cohort, and cleaning manifest. |
| `data/metadata/freeze_20261101/` | Game metadata, field definitions, and metadata manifest. The `data/` root also contains the original audit and quality tables. |
| `data/derived/`, `output/embedding-bge/`, `output/embedding-bge-sentences/` | Normalized model inputs and frozen review and fragment vectors. |
| `output/topic_selection/`, `output/topic_review/`, `output/clustering-bge/`, `output/baseline_nmf/` | Topic discovery and review artifacts, including the report's structured topic-weight package. |
| `output/rq1/`, `output/rq2_rq4/`, `output/rq3/`, `output/rq5/` | Reference results and analysis manifests for all five research questions. |

JSONL preserves review and author identifiers as stored. Use it when importing identifiers into another tool. If you open a CSV in a spreadsheet application, import identifier columns as text to preserve their digits. Treat the bundled snapshots and manifests as input and write regenerated artifacts to the paths in the README.

## Optional live collection

The analysis dataset came from Steam. The 50-game list and language targets are in [`games_clustering.json`](../src/config/games_clustering.json). The Steam collection scripts use the Steam review API and Steam Store metadata endpoints. Run live collection in a separate working copy after setting up the Python environment. Choose one command below. An internet connection is required. [Steam review API documentation](https://partner.steamgames.com/doc/webapi/IUserReviewsService)

```powershell
# Fetch one configured game with the report's window cutoff.
& $python -B scripts/collect_batch.py --end-date 2026-11-01 --limit 1

# Collect the configured 50 games with the same target cutoff.
& $python -B scripts/collect_batch.py --end-date 2026-11-01
```

The batch collector writes dated snapshots under `data/steam/`. Live responses can change with review edits, deletions, and API availability. Use the included snapshots and prepared inputs to reproduce RQ1–RQ5.
