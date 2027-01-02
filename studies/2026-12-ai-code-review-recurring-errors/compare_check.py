"""Small non-model controls for the comparative workflow."""

import unittest
from unittest.mock import patch
from pathlib import Path
from compare_cost import aggregate, price, reconcile, total
from compare_result import judge
from compare_review import decide, verify_lines
from compare_quality import normalized
from compare_run import order, repair


class Comparison(unittest.TestCase):
    def test_completed_workspaces(self):
        import fcntl
        import subprocess
        import tempfile
        import drive
        from closeout import retire

        with tempfile.TemporaryDirectory() as work:
            base = Path(work)
            root, data = base / "trial", base / "comparison"
            job = root / "series/1-new/01/author"
            project = job / "project"
            (project / ".git").mkdir(parents=True)
            (root / "new").mkdir()
            (job.parent / "decision.json").write_text('{"checks": [{}]}')
            foreign = data / "01/repairs" / ("a" * 64) / "project"
            (foreign / ".git").mkdir(parents=True)
            out_of_range = root / "series/1-new/11/carry"
            (out_of_range / ".git").mkdir(parents=True)

            (job / "patch").write_text("keep")
            (project / "file").write_text("recoverable")
            for path in (root / "lock", data / "lock", data / "quality-lock"):
                path.touch()
            retire(root, data)
            self.assertTrue(project.exists())  # Earlier, unmanaged study.
            # Start a new series and stop before its first author call.
            project_parent = root / "series"
            project_parent.rename(root / "held")
            with (patch("drive.ROOT", root), patch("compare_review.DATA", data), patch("drive.freeze"),
                  patch("drive.report", return_value=[]),
                  patch("drive.path_for", side_effect=InterruptedError)):
                with self.assertRaises(InterruptedError):
                    drive.coordinate()
            (root / "held").rename(project_parent)
            with (data / "lock").open() as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                with self.assertRaises(BlockingIOError):
                    retire(root, data)
            (root / "old").symlink_to(project, target_is_directory=True)
            with self.assertRaises(ValueError):
                retire(root, data)
            (root / "old").unlink()
            with patch("closeout.subprocess.run", side_effect=OSError):
                with self.assertRaises(OSError):
                    retire(root, data)
            self.assertTrue(project.exists())
            retire(root, data)
            retire(root, data)
            self.assertFalse(project.exists())
            self.assertTrue(foreign.is_dir())
            self.assertTrue(out_of_range.is_dir())
            self.assertTrue((root / "new").is_dir())
            self.assertEqual((job / "patch").read_text(), "keep")
            self.assertEqual(subprocess.check_output([
                "tar", "-I", "zstd --long=28", "-xOf", root / "working-copies.tar.zst",
                str((project / "file").relative_to(base)),
            ]), b"recoverable")

    def test_only_registered_repairs(self):
        import json
        import tempfile
        import drive
        from closeout import copies

        with tempfile.TemporaryDirectory() as work:
            root, data = Path(work) / "trial", Path(work) / "comparison"
            root.mkdir()
            with (patch("drive.ROOT", root), patch("compare_review.DATA", data),
                  patch("drive.freeze"), patch("drive.report", return_value=[]),
                  patch("drive.path_for", side_effect=InterruptedError)):
                with self.assertRaises(InterruptedError):
                    drive.coordinate()
            case = root / "series/1-old/01"
            case.mkdir(parents=True)
            (case / "decision.json").write_text('{"checks": [{}, {}]}')
            job = data / "01/repairs" / ("b" * 64)
            other = data / "02/repairs" / ("a" * 64)
            for policy, source in [("B", job), ("C", other)]:
                folder = data / "01" / policy
                folder.mkdir(parents=True)
                (folder / "outcome.json").write_text(json.dumps(
                    {"stages": [{}, {"source": str(source)}]}))
            targets = set(copies(root, data))
            self.assertIn(job / "project", targets)
            self.assertNotIn(other / "project", targets)
            self.assertIn(case / "repair/project", targets)

    def test_decisions(self):
        items = ["a", "b"]
        self.assertEqual(
            verify_lines(
                "1 DROP no reason\n2 DROP a.py:41 «return False» Die Funktion schließt den Aufruf damit vorher aus.",
                items,
                "src/a.py:41-43\n41:     return False",
            ),
            (["OPEN", "DROP"], True),
        )
        for text in (
            "1 DROP a.py:2 x",
            "1 KEEP why\n1 DROP t.py:2 w",
            "1 DROP t.py:2 b\n2 KEEP why\nnoise",
        ):
            self.assertEqual(verify_lines(text, items), (["OPEN", "OPEN"], False))

    def test_insufficient_evidence(self):
        for body in [
            "a.py:41 Im Versuch nicht reproduzierbar.",
            "a.py:41 «return False» Der Fehler war im Test nicht reproduzierbar.",
            "a.py:42 «return False» Die Funktion schließt den Aufruf damit vorher aus.",
        ]:
            decisions, ok = verify_lines(
                "1 DROP " + body, ["first"], "src/a.py:41-43\n41:     return False"
            )
            self.assertTrue(ok)
            with patch("compare_review.call", return_value=dict(votes=decisions)):
                self.assertFalse(
                    decide(
                        "C",
                        Path(),
                        "",
                        "",
                        1,
                        dict(passed=False, verdict="MAJOR error"),
                    )["passed"]
                )

    def test_missed_by_both_but_newly_admitted(self):
        rec = dict(
            candidates={"id": dict(patch="sha")},
            policies={
                p: dict(rounds=[dict(candidate="id", claims={})], automatic=p != "A")
                for p in "ABC"
            },
        )
        masked = dict(claims={}, patches=["sha"])
        ruling = dict(
            claims={},
            patches={
                "sha": dict(evidence="test", defects={"x": "failure"}, open=False)
            },
        )
        out = judge(rec, masked, ruling)
        self.assertEqual(out["B"]["new_escapes"], ["x"])
        self.assertEqual(out["B"]["new_remaining"], [])

    def test_verify(self):
        a = {"passed": False, "verdict": "1. **MAJOR** bad\n2. **BLOCKER** important"}
        with patch(
            "compare_review.call", return_value=dict(votes=["DROP", "OPEN"])
        ) as mock:
            r = decide("C", Path(), "", "", 1, a)
            self.assertFalse(r["passed"])
            self.assertEqual(r["verdict"], "2. **BLOCKER** important")
            self.assertEqual([x[1] for x in normalized(dict(review=r))], [False, True])
            self.assertTrue(
                decide(
                    "C", Path(), "", "", 1, dict(passed=True, verdict="No findings.")
                )["passed"]
            )
            self.assertEqual(mock.call_count, 1)

    def test_order_and_reuse(self):
        self.assertEqual([order(i) for i in [1, 2]], ["BC", "CB"])
        with (
            patch("compare_run.paths", return_value=(0, 0, "old", Path("/x"), None)),
            patch("compare_run.read", return_value={"checks": [{}, dict(a=3)]}),
            patch.object(Path, "exists", return_value=True),
            patch.object(Path, "read_text", return_value="bytes"),
            patch("compare_run.run_author") as launch,
        ):
            self.assertEqual(repair(1, "C", "bytes"), (Path("/x/repair"), dict(a=3)))
            with self.assertRaises(ValueError):
                repair(1, "A", "other")
            launch.assert_not_called()

    def test_ledger(self):
        cost = price(
            dict(
                usage=dict(input_tokens=19, cached_input_tokens=12, output_tokens=3),
                cpu_s=4,
                elapsed=2,
                command_s=1.5,
            )
        )
        self.assertEqual((cost["fresh"], cost["cache"], cost["wall"]), (7, 12, 2))
        self.assertEqual(price(dict(cpu=None, elapsed=3))["missing_cpu"], 1)
        self.assertEqual(
            price(
                dict(
                    usage_incomplete=True,
                    usage=dict(input_tokens=0, cached_input_tokens=0, output_tokens=0),
                    elapsed=1,
                )
            )["partial_usage"],
            1,
        )
        r = dict(
            charges=[dict(thread="x")],
            cost=cost,
            rep=1,
            task=1,
            arm="old",
            repaired=True,
        )
        with self.assertRaises(ValueError):
            aggregate([r, r])
        reconcile(r, r)
        with self.assertRaises(ValueError):
            reconcile(r, {**r, "cost": total([])})

    def test_miss_even_after_green(self):
        c = dict(candidate="id", claims={"a": True, "b": True})
        silent = dict(candidate="id", claims={})
        rec = dict(
            candidates={"id": dict(patch="sha")},
            policies={
                p: dict(rounds=[c if p == "A" else silent], automatic=p != "A")
                for p in "ABC"
            },
        )
        masked = dict(claims={k: dict(patch="sha") for k in "ab"}, patches=["sha"])
        ruling = dict(
            claims={
                k: dict(evidence="proof", detects=["x"], label="valid") for k in "ab"
            },
            patches={
                "sha": dict(evidence="test", defects={"x": "failure"}, open=False)
            },
        )
        out = judge(rec, masked, ruling)
        self.assertEqual(out["A"]["initial"]["hits"], ["x"])
        self.assertEqual(out["C"]["lost"], ["x"])
        self.assertEqual(out["C"]["escaped"], ["x"])
        self.assertFalse(out["C"]["accepted"])
        ruling["claims"]["b"]["detects"] = ["y"]
        with self.assertRaises(ValueError):
            judge(rec, masked, ruling)


if __name__ == "__main__":
    unittest.main()
