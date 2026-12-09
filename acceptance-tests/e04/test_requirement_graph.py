import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "engineering-execution-harness-v0.2"))
from requirement_graph import TaskGraphError, extract_requirement_ids, validate_graph


def task(task_id="T01", refs=None, deps=None):
    return {
        "id": task_id,
        "requirement_refs": refs or ["E01"],
        "objective": "Implement the scoped requirement.",
        "depends_on": deps or [],
        "scope": ["src/controller.py"],
        "acceptance": ["The protected acceptance check passes."],
        "gates": [{"name": "unit", "argv": ["python3", "-m", "unittest"], "timeout": 10}],
        "deliverables": ["Verified source change"],
        "priority": 1,
        "retry_budget": 2,
        "status": "PENDING",
        "session_id": None,
        "checkpoint": None,
        "evidence_refs": [],
    }


class RequirementGraphTests(unittest.TestCase):
    def test_extracts_only_requirement_section_headings(self):
        source = "## E01 — Install\n- verify dependencies\n## E02 — Execution\nE13 is mentioned here"
        self.assertEqual(extract_requirement_ids(source), {"E01", "E02"})

    def test_accepts_complete_covered_acyclic_graph(self):
        first = task("T01", ["E01"])
        second = task("T02", ["E02"], ["T01"])
        graph = validate_graph([first, second], {"E01", "E02"})
        self.assertEqual([item["id"] for item in graph], ["T01", "T02"])

    def test_rejects_duplicate_task_ids(self):
        with self.assertRaises(TaskGraphError):
            validate_graph([task("T01"), task("T01")], {"E01"})

    def test_rejects_missing_acceptance_criteria(self):
        candidate = task()
        candidate["acceptance"] = []
        with self.assertRaises(TaskGraphError):
            validate_graph([candidate], {"E01"})

    def test_rejects_requirement_coverage_gaps(self):
        with self.assertRaises(TaskGraphError):
            validate_graph([task(refs=["E01"])], {"E01", "E02"})

    def test_rejects_unknown_requirement_references(self):
        with self.assertRaises(TaskGraphError):
            validate_graph([task(refs=["E99"])], {"E01"})

    def test_rejects_unknown_dependencies(self):
        with self.assertRaises(TaskGraphError):
            validate_graph([task(deps=["missing"])], {"E01"})

    def test_rejects_dependency_cycles(self):
        first = task("T01", ["E01"], ["T02"])
        second = task("T02", ["E02"], ["T01"])
        with self.assertRaises(TaskGraphError):
            validate_graph([first, second], {"E01", "E02"})


if __name__ == "__main__":
    unittest.main()
