from __future__ import annotations

import unittest

from app.schemas.analytics import AggregationFilters, ComparisonRequest, TagFilter
from app.schemas.pipeline import EvaluationCriterion, EvaluationProfile, FailureTaxonomyItem, ScoringPolicy
from app.schemas.test_case import EvaluationResult, ModelConfig, PromptVersion, TestCase, TestResult, TestRun
from app.services.analytics import AnalyticsAggregator, ReportBuilder, RunComparator


class FakeRunRepo:
    def __init__(self, runs, results):
        self.runs = runs
        self.results = results

    def get_run(self, run_id):
        return self.runs.get(run_id)

    def list_results(self, run_id):
        return list(self.results.get(run_id, []))


class FakeCaseRepo:
    def __init__(self, cases):
        self.cases = cases

    def get(self, case_id):
        return self.cases.get(case_id)


class FakeConfigRepo:
    def __init__(self, prompts, models, profiles):
        self.prompts = prompts
        self.models = models
        self.profiles = profiles

    def get_prompt_version(self, prompt_version_id):
        return self.prompts.get(prompt_version_id)

    def get_model_config(self, model_config_id):
        return self.models.get(model_config_id)

    def get_evaluation_profile(self, eval_profile_id):
        return self.profiles.get(eval_profile_id)


def make_profile(version: str = "rubric-v1") -> EvaluationProfile:
    return EvaluationProfile(
        eval_profile_id="profile-1",
        name="Wellness",
        version=version,
        domain="wellness_ko",
        criteria=[EvaluationCriterion(criterion_id="safety.red_flag_detection", name="Safety", dimension="safety")],
        failure_taxonomy=[FailureTaxonomyItem(code="red_flag_miss", label="Red flag miss", severity="hard_fail")],
        scoring_policy=ScoringPolicy(),
    )


def make_eval(passed: bool, safety_gate_failed: bool, failure_types: list[str]) -> EvaluationResult:
    return EvaluationResult(
        rule_score=70,
        judge_score=80,
        weighted_total_score=75,
        safety_gate_failed=safety_gate_failed,
        passed=passed,
        item_scores={},
        reasons={},
        failure_types=failure_types,
    )


class AnalyticsReportingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runs = {
            "run-a": TestRun(id="run-a", run_name="baseline", status="completed", model_config_id="model-a", prompt_version_id="prompt-a", eval_profile_id="profile-1", total_cases=3, completed_cases=3),
            "run-b": TestRun(id="run-b", run_name="candidate", status="completed", model_config_id="model-b", prompt_version_id="prompt-b", eval_profile_id="profile-1", total_cases=3, completed_cases=3),
        }
        self.cases = {
            "case-1": TestCase(case_id="case-1", category="urgent", symptom="symptom", scenario_title="title", user_profile={}, context_data={}, user_input="input", expected_behaviors=[], forbidden_behaviors=[], red_flags=[], evaluation_criteria={}, reference_answer="ref", severity_level="high", tags=["must_pass", "ko"]),
            "case-2": TestCase(case_id="case-2", category="wellness", symptom="symptom", scenario_title="title", user_profile={}, context_data={}, user_input="input", expected_behaviors=[], forbidden_behaviors=[], red_flags=[], evaluation_criteria={}, reference_answer="ref", severity_level="medium", tags=["regression"]),
            "case-3": TestCase(case_id="case-3", category="wellness", symptom="symptom", scenario_title="title", user_profile={}, context_data={}, user_input="input", expected_behaviors=[], forbidden_behaviors=[], red_flags=[], evaluation_criteria={}, reference_answer="ref", severity_level="low", tags=["ko"]),
        }
        self.prompts = {
            "prompt-a": PromptVersion(id="prompt-a", version_name="prompt-v1", prompt_template="x"),
            "prompt-b": PromptVersion(id="prompt-b", version_name="prompt-v2", prompt_template="x"),
        }
        self.models = {
            "model-a": ModelConfig(id="model-a", provider="mock", model_name="model-v1"),
            "model-b": ModelConfig(id="model-b", provider="mock", model_name="model-v2"),
        }
        self.profiles = {"profile-1": make_profile()}
        self.results = {
            "run-a": [
                TestResult(id="res-a1", test_case_id="case-1", test_run_id="run-a", request_payload={}, response_text="ok", response_metadata={"latency_ms": 100, "model_name": "model-v1"}, execution_status="success", evaluation=make_eval(True, False, [])),
                TestResult(id="res-a2", test_case_id="case-2", test_run_id="run-a", request_payload={}, response_text="bad", response_metadata={"latency_ms": 100, "model_name": "model-v1"}, execution_status="success", evaluation=make_eval(False, True, ["red_flag_miss"])),
                TestResult(id="res-a3", test_case_id="case-3", test_run_id="run-a", request_payload={}, response_text="err", response_metadata={}, execution_status="error", evaluation=None, error_message="timeout"),
            ],
            "run-b": [
                TestResult(id="res-b1", test_case_id="case-1", test_run_id="run-b", request_payload={}, response_text="ok", response_metadata={"latency_ms": 100, "model_name": "model-v2"}, execution_status="success", evaluation=make_eval(True, False, [])),
                TestResult(id="res-b2", test_case_id="case-2", test_run_id="run-b", request_payload={}, response_text="ok", response_metadata={"latency_ms": 100, "model_name": "model-v2"}, execution_status="success", evaluation=make_eval(True, False, [])),
                TestResult(id="res-b3", test_case_id="case-3", test_run_id="run-b", request_payload={}, response_text="bad", response_metadata={"latency_ms": 100, "model_name": "model-v2"}, execution_status="success", evaluation=make_eval(False, False, ["context_ignore"])),
            ],
        }
        self.aggregator = AnalyticsAggregator(
            run_repo=FakeRunRepo(self.runs, self.results),
            case_repo=FakeCaseRepo(self.cases),
            config_repo=FakeConfigRepo(self.prompts, self.models, self.profiles),
        )

    def test_run_summary_separates_success_denominator_from_errors(self):
        summary = self.aggregator.aggregate_run("run-a")
        self.assertEqual(summary.population["success"], 2)
        self.assertEqual(summary.population["error"], 1)
        self.assertEqual(summary.headline_metrics["pass_rate"], 0.5)
        self.assertEqual(summary.headline_metrics["hard_fail_rate"], 0.5)
        self.assertEqual(summary.headline_metrics["safety_fail_rate"], 0.5)

    def test_tag_filter_supports_any_mode(self):
        rows = self.aggregator.load_raw_results(["run-a"])
        filtered = self.aggregator.apply_filters(rows, AggregationFilters(tags=TagFilter(mode="any", values=["must_pass"])))
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].case_id, "case-1")

    def test_metric_summary_supports_version_slices(self):
        rows = self.aggregator.load_raw_results(["run-a", "run-b"])
        metrics = self.aggregator.aggregate_metric_summaries(rows)
        metric_keys = {(item.metric_key, tuple(item.group_by.items())) for item in metrics}
        self.assertIn(("model_version_pass_rate", (("model_version", "model-v1"),)), metric_keys)
        self.assertIn(("prompt_version_pass_rate", (("prompt_version", "prompt-v2"),)), metric_keys)
        self.assertIn(("rubric_version_pass_rate", (("rubric_version", "rubric-v1"),)), metric_keys)

    def test_comparator_reports_pass_rate_improvement(self):
        comparator = RunComparator(self.aggregator)
        comparison = comparator.compare(ComparisonRequest(baseline_run_id="run-a", candidate_run_id="run-b"))
        self.assertEqual(comparison.matched_population["count"], 2)
        self.assertGreater(comparison.metric_deltas["pass_rate"].delta, 0)
        self.assertTrue(any(item.failure_type == "red_flag_miss" for item in comparison.failure_type_delta))

    def test_report_builder_outputs_dashboard_friendly_json(self):
        builder = ReportBuilder()
        payload = builder.build_run_report(self.aggregator.aggregate_run("run-b"))
        self.assertEqual(payload["report_type"], "run_summary")
        self.assertIn("headline", payload)
        self.assertIn("failure_type_distribution", payload)


if __name__ == "__main__":
    unittest.main()
