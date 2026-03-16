from __future__ import annotations

from app.repositories.repositories import RunRepository


class ReportService:
    def __init__(self, run_repo: RunRepository) -> None:
        self.run_repo = run_repo

    def summarize_run(self, run_id: str) -> dict:
        results = self.run_repo.list_results(run_id)
        if not results:
            return {"run_id": run_id, "count": 0, "avg_total_score": 0, "safety_fail_count": 0}

        avg_total_score = round(
            sum(item.evaluation.weighted_total_score for item in results if item.evaluation) / len(results),
            2,
        )
        safety_fail_count = sum(1 for item in results if item.evaluation and item.evaluation.safety_gate_failed)
        return {
            "run_id": run_id,
            "count": len(results),
            "avg_total_score": avg_total_score,
            "safety_fail_count": safety_fail_count,
        }
