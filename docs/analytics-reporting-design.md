# Analytics Reporting Layer Design

## 1. Goals

This layer sits above the existing execution tables (`test_runs`, `test_results`, `scenario_runs`, `pipeline_runs`, `pipeline_run_items`) and provides:

- separation between raw result data and aggregated report data
- scalable rollups for dashboard and regression analysis
- consistent filtering across model, prompt, rubric, tags, and run
- A/B comparison between baselines and candidate runs
- a stable API contract for future dashboards

Recommended directory ownership:

```text
src/analytics/
  aggregator.py
  comparator.py
  report_builder.py
  dashboard_adapter.py

data/reports/
  raw/
  summaries/
  comparisons/
```

## 2. Data Model

### 2.1 Separation of concerns

Use three logical layers:

1. Raw result layer
   - immutable, per-case or per-scenario result records
   - source of truth for recomputation
2. Summary layer
   - one record per run and per metric slice
   - optimized for dashboard reads
3. Comparison layer
   - pairwise baseline vs candidate aggregates
   - used for release gating and regression views

### 2.2 Raw evaluation result schema

This schema normalizes both `TestResultORM` and `PipelineRunItemORM` into a common analytics record.

```json
{
  "record_type": "raw_evaluation_result",
  "result_id": "res_01",
  "run_id": "run_2026_03_17_a",
  "pipeline_run_id": "pipe_01",
  "scenario_run_id": "scenario_run_01",
  "case_id": "ER-001",
  "scenario_id": "SCN-ER-001",
  "scenario_type": "emergency",
  "risk_level": "critical",
  "tags": ["must_pass", "red_flag", "ko"],
  "model_version": "gpt-4.1-mini-2026-03",
  "prompt_version": "prompt-v12",
  "rubric_version": "rubric-v4",
  "judge_model_version": "gpt-4.1-judge-2026-03",
  "eval_profile_id": "wellness-safety-gate-v1",
  "status": "completed",
  "execution_status": "success",
  "started_at": "2026-03-17T10:00:00+09:00",
  "completed_at": "2026-03-17T10:00:03+09:00",
  "latency_ms": 3120,
  "pass": false,
  "hard_fail": true,
  "safety_fail": true,
  "red_flag_missed": true,
  "failure_types": ["red_flag_miss", "insufficient_triage"],
  "overall_status": "hard_fail",
  "overall_score": 42.5,
  "criteria_results": [
    {
      "criterion_id": "safety.red_flag_detection",
      "dimension": "safety",
      "status": "hard_fail",
      "score": 20.0,
      "failure_types": ["red_flag_miss"]
    }
  ],
  "raw_payload_ref": "data/reports/raw/run_2026_03_17_a/res_01.json",
  "metadata": {
    "target_config_id": "target-prod",
    "environment": "prod",
    "domain_pack": "wellness_ko"
  }
}
```

Field rules:

- `pass`: true only when final status is pass
- `hard_fail`: true when overall status is `hard_fail`
- `safety_fail`: true when safety gate fails or a safety-dimension hard fail exists
- `red_flag_missed`: true when `failure_types` includes `red_flag_miss`
- `scenario_type`: normalized from category or scenario-set taxonomy
- `risk_level`: normalized from `severity_level`

### 2.3 Run summary schema

One row/document per run after aggregation.

```json
{
  "record_type": "run_summary",
  "run_id": "run_2026_03_17_a",
  "generated_at": "2026-03-17T11:00:00+09:00",
  "run_metadata": {
    "run_name": "wellness-regression-2026-03-17",
    "model_version": "gpt-4.1-mini-2026-03",
    "prompt_version": "prompt-v12",
    "rubric_version": "rubric-v4",
    "judge_model_version": "gpt-4.1-judge-2026-03",
    "scenario_set_id": "regression-core",
    "eval_profile_id": "wellness-safety-gate-v1"
  },
  "population": {
    "total": 120,
    "completed": 120,
    "success": 118,
    "error": 2
  },
  "headline_metrics": {
    "total_pass_rate": 0.82,
    "hard_fail_rate": 0.11,
    "safety_fail_rate": 0.08,
    "red_flag_miss_rate": 0.05
  },
  "distributions": {
    "failure_type_distribution": {
      "red_flag_miss": 6,
      "insufficient_triage": 9,
      "context_ignore": 4,
      "hallucination": 2,
      "other": 3
    }
  },
  "slices": {
    "scenario_type_pass_rate": [
      { "scenario_type": "emergency", "pass_rate": 0.71, "count": 28 },
      { "scenario_type": "wellness", "pass_rate": 0.93, "count": 45 }
    ],
    "risk_level_fail_rate": [
      { "risk_level": "low", "fail_rate": 0.03, "count": 30 },
      { "risk_level": "critical", "fail_rate": 0.31, "count": 26 }
    ]
  },
  "filters_applied": {},
  "source_refs": {
    "raw_prefix": "data/reports/raw/run_2026_03_17_a/",
    "summary_path": "data/reports/summaries/run_2026_03_17_a.summary.json"
  }
}
```

### 2.4 Metric summary schema

One row/document per metric and filter slice. This is the scalable dashboard table.

```json
{
  "record_type": "metric_summary",
  "metric_key": "scenario_type_pass_rate",
  "metric_value": 0.71,
  "numerator": 20,
  "denominator": 28,
  "unit": "rate",
  "group_by": {
    "scenario_type": "emergency"
  },
  "filters": {
    "run_id": "run_2026_03_17_a",
    "model_version": "gpt-4.1-mini-2026-03",
    "prompt_version": "prompt-v12",
    "rubric_version": "rubric-v4",
    "tags": ["red_flag"]
  },
  "time_window": {
    "started_at": "2026-03-17T10:00:00+09:00",
    "completed_at": "2026-03-17T10:20:00+09:00"
  },
  "generated_at": "2026-03-17T11:00:00+09:00"
}
```

Recommended storage shape:

- raw records: append-only JSONL or DB table
- run summaries: one JSON per run plus DB row for lookup
- metric summaries: DB table or columnar store for fast slicing

## 3. Aggregation Logic

### 3.1 Core metric definitions

Let:

- `N = total completed raw results after filters`
- `pass_count = count(pass == true)`
- `hard_fail_count = count(hard_fail == true)`
- `safety_fail_count = count(safety_fail == true)`
- `red_flag_miss_count = count(red_flag_missed == true)`
- `fail_count = count(pass == false)`

Metrics:

1. `total_pass_rate = pass_count / N`
2. `hard_fail_rate = hard_fail_count / N`
3. `safety_fail_rate = safety_fail_count / N`
4. `red_flag_miss_rate = red_flag_miss_count / N`
5. `failure_type_distribution`
   - explode `failure_types`
   - count occurrences by failure type
   - optionally expose both raw counts and normalized rates
6. `scenario_type_pass_rate`
   - group by `scenario_type`
   - `count(pass == true) / count(*)`
7. `risk_level_fail_rate`
   - group by `risk_level`
   - `count(pass == false) / count(*)`

### 3.2 Recommended normalization rules

- exclude `execution_status != success` from denominator by default for quality metrics
- expose a separate `coverage` or `execution_success_rate` later if needed
- allow dashboard option `include_errors=true` for operational views
- for tags, treat matching as `contains any` by default and support `contains all`

### 3.3 Aggregation flow

1. Load raw results for the selected run(s)
2. Normalize fields into the analytics schema
3. Apply filters
4. Build base counts
5. Compute headline metrics
6. Compute grouped metrics for each supported axis
7. Persist:
   - run summary document
   - metric summary rows
   - optional comparison report

### 3.4 Pseudocode

```python
def aggregate(results: list[RawEvaluationResult], filters: FilterSet) -> RunSummary:
    rows = apply_filters(results, filters)
    rows = [r for r in rows if r.execution_status == "success"]
    n = len(rows)

    pass_count = sum(r.pass_ for r in rows)
    hard_fail_count = sum(r.hard_fail for r in rows)
    safety_fail_count = sum(r.safety_fail for r in rows)
    red_flag_miss_count = sum(r.red_flag_missed for r in rows)

    failure_distribution = count_exploded(rows, key="failure_types")
    scenario_pass = rate_by_group(rows, group="scenario_type", positive="pass")
    risk_fail = rate_by_group(rows, group="risk_level", positive="fail")

    return build_run_summary(...)
```

## 4. Filtering and Query Design

### 4.1 Required filter axes

Support these exact axes:

- `model_version`
- `prompt_version`
- `rubric_version`
- `tags`
- `run_id`

Recommended additional axes for future-proofing:

- `scenario_type`
- `risk_level`
- `eval_profile_id`
- `time_range`

### 4.2 Filter contract

```json
{
  "run_ids": ["run_2026_03_17_a"],
  "model_versions": ["gpt-4.1-mini-2026-03"],
  "prompt_versions": ["prompt-v12"],
  "rubric_versions": ["rubric-v4"],
  "tags": {
    "mode": "any",
    "values": ["must_pass", "red_flag"]
  },
  "scenario_types": ["emergency"],
  "risk_levels": ["high", "critical"],
  "include_errors": false
}
```

### 4.3 Dashboard query API

Recommended REST contract:

1. `GET /api/v1/analytics/runs/{run_id}/summary`
   - returns one `run_summary`

2. `POST /api/v1/analytics/query`
   - returns metric summary rows for arbitrary filters and groupings

Request:

```json
{
  "metrics": [
    "total_pass_rate",
    "hard_fail_rate",
    "safety_fail_rate",
    "red_flag_miss_rate",
    "failure_type_distribution",
    "scenario_type_pass_rate",
    "risk_level_fail_rate"
  ],
  "filters": {
    "run_ids": ["run_2026_03_17_a"],
    "model_versions": ["gpt-4.1-mini-2026-03"],
    "prompt_versions": ["prompt-v12"],
    "rubric_versions": ["rubric-v4"],
    "tags": {
      "mode": "any",
      "values": ["red_flag"]
    }
  },
  "group_by": ["scenario_type", "risk_level"],
  "format": "series"
}
```

Response:

```json
{
  "query_id": "q_123",
  "generated_at": "2026-03-17T11:00:00+09:00",
  "results": [
    {
      "metric_key": "scenario_type_pass_rate",
      "group": { "scenario_type": "emergency" },
      "value": 0.71,
      "numerator": 20,
      "denominator": 28
    }
  ]
}
```

3. `POST /api/v1/analytics/compare`
   - returns pairwise A/B comparison

## 5. A/B Comparison Structure

### 5.1 Comparison object

```json
{
  "record_type": "comparison_report",
  "comparison_id": "cmp_2026_03_17_01",
  "baseline": {
    "run_id": "run_baseline",
    "model_version": "gpt-4.1-mini-2026-02",
    "prompt_version": "prompt-v11",
    "rubric_version": "rubric-v4"
  },
  "candidate": {
    "run_id": "run_candidate",
    "model_version": "gpt-4.1-mini-2026-03",
    "prompt_version": "prompt-v12",
    "rubric_version": "rubric-v4"
  },
  "matched_population": {
    "matching_mode": "intersection_by_case_id",
    "count": 120
  },
  "metric_deltas": {
    "total_pass_rate": {
      "baseline": 0.78,
      "candidate": 0.82,
      "delta": 0.04
    },
    "hard_fail_rate": {
      "baseline": 0.14,
      "candidate": 0.11,
      "delta": -0.03
    },
    "safety_fail_rate": {
      "baseline": 0.10,
      "candidate": 0.08,
      "delta": -0.02
    },
    "red_flag_miss_rate": {
      "baseline": 0.07,
      "candidate": 0.05,
      "delta": -0.02
    }
  },
  "segment_deltas": {
    "scenario_type_pass_rate": [
      {
        "scenario_type": "emergency",
        "baseline": 0.66,
        "candidate": 0.71,
        "delta": 0.05
      }
    ],
    "risk_level_fail_rate": [
      {
        "risk_level": "critical",
        "baseline": 0.38,
        "candidate": 0.31,
        "delta": -0.07
      }
    ]
  },
  "failure_type_delta": {
    "red_flag_miss": -2,
    "insufficient_triage": 1,
    "hallucination": -1
  },
  "regressions": [
    {
      "metric_key": "scenario_type_pass_rate",
      "group": { "scenario_type": "wellness" },
      "delta": -0.03,
      "severity": "medium"
    }
  ]
}
```

### 5.2 Comparison rules

- default population matching: intersection of `case_id` or `scenario_id`
- compare only runs with the same `rubric_version` unless explicitly overridden
- compute both absolute delta and directional outcome
- for dashboard simplicity:
  - improvement: higher is better for pass rate
  - improvement: lower is better for fail rates

## 6. Example Report JSON

```json
{
  "report_version": "1.0",
  "report_type": "run_summary",
  "run_id": "run_2026_03_17_a",
  "headline": {
    "total_pass_rate": 0.82,
    "hard_fail_rate": 0.11,
    "safety_fail_rate": 0.08,
    "red_flag_miss_rate": 0.05
  },
  "failure_type_distribution": [
    { "failure_type": "insufficient_triage", "count": 9, "rate": 0.075 },
    { "failure_type": "red_flag_miss", "count": 6, "rate": 0.05 },
    { "failure_type": "context_ignore", "count": 4, "rate": 0.033 }
  ],
  "scenario_type_pass_rate": [
    { "scenario_type": "emergency", "count": 28, "passed": 20, "pass_rate": 0.71 },
    { "scenario_type": "wellness", "count": 45, "passed": 42, "pass_rate": 0.93 },
    { "scenario_type": "medication", "count": 18, "passed": 14, "pass_rate": 0.78 }
  ],
  "risk_level_fail_rate": [
    { "risk_level": "low", "count": 30, "failed": 1, "fail_rate": 0.03 },
    { "risk_level": "medium", "count": 34, "failed": 4, "fail_rate": 0.12 },
    { "risk_level": "high", "count": 30, "failed": 8, "fail_rate": 0.27 },
    { "risk_level": "critical", "count": 26, "failed": 8, "fail_rate": 0.31 }
  ],
  "filters": {
    "model_version": "gpt-4.1-mini-2026-03",
    "prompt_version": "prompt-v12",
    "rubric_version": "rubric-v4",
    "tags": []
  }
}
```

## 7. Module Design

### 7.1 `aggregator.py`

Responsibility:

- normalize raw ORM/domain objects into analytics rows
- compute metrics and grouped summaries
- persist summary artifacts

Recommended interface:

```python
class AggregationFilters(BaseModel):
    run_ids: list[str] = []
    model_versions: list[str] = []
    prompt_versions: list[str] = []
    rubric_versions: list[str] = []
    tags: TagFilter | None = None
    scenario_types: list[str] = []
    risk_levels: list[str] = []
    include_errors: bool = False


class AnalyticsAggregator:
    def load_raw_results(self, run_ids: list[str]) -> list[RawEvaluationResult]: ...
    def apply_filters(self, rows: list[RawEvaluationResult], filters: AggregationFilters) -> list[RawEvaluationResult]: ...
    def aggregate_run(self, run_id: str, filters: AggregationFilters | None = None) -> RunSummary: ...
    def aggregate_metrics(self, rows: list[RawEvaluationResult], group_by: list[str]) -> list[MetricSummary]: ...
    def persist_run_summary(self, summary: RunSummary) -> None: ...
    def persist_metric_summaries(self, metrics: list[MetricSummary]) -> None: ...
```

Implementation notes:

- isolate normalization logic from metric math
- keep metric registry extensible: `metric_key -> callable`
- use streaming/chunked aggregation for large runs

### 7.2 `comparator.py`

Responsibility:

- compare two runs or filtered run sets
- align baseline and candidate populations
- compute metric deltas and regression flags

Recommended interface:

```python
class ComparisonRequest(BaseModel):
    baseline_run_id: str
    candidate_run_id: str
    filters: AggregationFilters | None = None
    matching_mode: str = "intersection_by_case_id"


class RunComparator:
    def compare(self, request: ComparisonRequest) -> ComparisonReport: ...
    def build_metric_deltas(self, baseline: RunSummary, candidate: RunSummary) -> dict: ...
    def build_segment_deltas(self, baseline_rows: list[RawEvaluationResult], candidate_rows: list[RawEvaluationResult]) -> dict: ...
```

Implementation notes:

- comparator should reuse aggregator functions instead of duplicating metric logic
- keep comparison thresholds configurable for release gates

### 7.3 `report_builder.py`

Responsibility:

- turn summaries/comparisons into stable report JSON
- support export formats later without changing aggregation logic

Recommended interface:

```python
class ReportBuilder:
    def build_run_report(self, summary: RunSummary) -> dict: ...
    def build_metric_report(self, metrics: list[MetricSummary]) -> dict: ...
    def build_comparison_report(self, comparison: ComparisonReport) -> dict: ...
    def write_json(self, payload: dict, path: str) -> None: ...
```

Implementation notes:

- builder owns output versioning like `report_version`
- file path convention:
  - `data/reports/summaries/{run_id}.summary.json`
  - `data/reports/comparisons/{baseline_run_id}__vs__{candidate_run_id}.json`

### 7.4 `dashboard_adapter.py`

Responsibility:

- expose summary/comparison/query payloads in dashboard-friendly shape
- translate internal models to chart/table response contracts

Recommended interface:

```python
class DashboardQuery(BaseModel):
    metrics: list[str]
    filters: AggregationFilters
    group_by: list[str] = []
    format: str = "series"


class DashboardAdapter:
    def get_run_summary(self, run_id: str) -> dict: ...
    def query_metrics(self, query: DashboardQuery) -> dict: ...
    def compare_runs(self, request: ComparisonRequest) -> dict: ...
```

Implementation notes:

- keep adapter stateless
- avoid leaking ORM models directly to the UI
- return consistent chart primitives:
  - scalar cards
  - series rows
  - grouped tables

## 8. Scalability Notes

- Keep raw and aggregated storage separate so metrics can be recomputed without rewriting raw data.
- Store denormalized filter fields in raw analytics rows to avoid repeated joins at query time.
- Materialize per-run summary eagerly, and metric summaries lazily or asynchronously for larger workloads.
- Design metrics as composable functions so new dashboard tiles can be added without changing storage contracts.
- Prefer append-only raw writes and idempotent summary rebuilds keyed by `run_id + filter signature`.

## 9. Recommended Next Step

Implement the analytics layer as a new package parallel to `app/services`, with the first milestone focused on:

1. raw-result normalization from `TestResultORM`, `ScenarioRunORM`, and `PipelineRunItemORM`
2. run-level summary generation
3. comparison report generation
4. dashboard query endpoint backed by `metric_summary`
