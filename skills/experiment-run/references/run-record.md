# Run record schema

One JSON object per line in `ledger.jsonl`, written only by `ledger.py log`. Fields mirror the data
models of MLflow (run info, params, metrics, tags, artifacts) and W&B (config, summary, notes, tags),
so the ledger can be exported to either tracker without renaming anything.

| Field | Meaning | MLflow | W&B |
|---|---|---|---|
| `run_id` | `R-NNNN`, unique, never reused | `run_name` / tag | `name` |
| `experiment_id` | `E-NNN`, `baseline`, or `noise-floor` | experiment / tag | `group` |
| `hypothesis_id` | `H-NNN` | tag | config |
| `parent_run_id` | run it is compared with | `mlflow.parentRunId` | config |
| `status` | `RUNNING`, `FINISHED`, `FAILED`, `KILLED` | run status (same values) | state |
| `split` | `dev` or `test` | tag | config |
| `verifies` | for test runs: the dev run verified | tag | config |
| `start_time`, `end_time` | ISO 8601 UTC | start/end time | created/runtime |
| `git_commit`, `git_dirty` | code version | `mlflow.source.git.commit` | git info |
| `params` | flattened config, dot keys (`optim.lr`) | params | config (dot-flattened) |
| `seeds` | list of seeds covered by this record | param | config |
| `data_version` | dataset hash or tag | dataset input | artifact version |
| `env` | python, platform, key packages, hardware | tags | system metadata |
| `metrics` | name → value, or list of per-seed values | metrics (last value) | summary |
| `global_score`, `disqualified`, `targets_met` | from the frozen spec at log time | metrics / tags | summary |
| `cost` | `gpu_hours`, `usd`, `wall_seconds` | metrics | summary |
| `artifacts` | paths in the code repo | artifacts | artifacts |
| `tags`, `notes` | free labels, one-line note | tags, description | tags, notes |
| `spec_hash` | metrics.json hash used for scoring | tag | config |
| `retest_reason` | why the locked test set was used again | tag | config |

Events (`"type": "event"`) share the file: `escalate`, `resume`, `review` (with `run` and `verdict`).

## Exporting
- MLflow: for each record, `mlflow.start_run(run_name=run_id)`, `log_params(params)`,
  `log_metrics({k: mean})`, `set_tags({...})`, then end with the same status.
- W&B: `wandb.init(name=run_id, group=experiment_id, config=params, tags=tags, notes=notes)`,
  then `run.summary.update(metrics)`.
Keep the ledger as the source of truth; trackers are views.
