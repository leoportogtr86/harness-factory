import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from harness_factory.cli import main
from harness_factory.generate import generate, scan, STACKS
from harness_factory.evaluate import validate, evaluate, metrics
from harness_factory.refine import propose, apply
from harness_factory.project import HarnessError, read_text, safe_path, read_json, atomic_replace, write_new


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def init(self, stack="python"):
        generate(self.root, stack)

    def test_all_stacks(self):
        for stack in STACKS:
            with self.subTest(stack=stack), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                generate(root, stack)
                self.assertTrue(validate(root)["ok"])
                self.assertTrue(evaluate(root, False)["ok"])

    def test_scan_single_and_ambiguous(self):
        (self.root / "pom.xml").touch()
        self.assertEqual(scan(self.root)["stack_sugerida"], "java-spring")
        (self.root / "package.json").touch()
        self.assertIsNone(scan(self.root)["stack_sugerida"])

    def test_dry_run(self):
        self.assertTrue(generate(self.root, "node", True)["dry_run"])
        self.assertFalse((self.root / "AGENTS.md").exists())

    def test_no_overwrite(self):
        (self.root / "AGENTS.md").write_text("original")
        with self.assertRaises(HarnessError):
            self.init()
        self.assertEqual((self.root / "AGENTS.md").read_text(), "original")
        self.assertFalse((self.root / ".harness").exists())

    def test_path_traversal(self):
        with self.assertRaises(HarnessError):
            safe_path(self.root, "../x")

    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.root / ".harness").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(HarnessError):
                self.init()

    def test_validate_missing_heading(self):
        self.init()
        p = self.root / "AGENTS.md"
        p.write_text(p.read_text().replace("## Validação", "## Outros"))
        self.assertFalse(validate(self.root)["ok"])
        self.assertFalse(evaluate(self.root)["registrado"])

    def test_invalid_eval_path(self):
        self.init()
        p = self.root / ".harness/evals.json"
        data = json.loads(p.read_text())
        data["checks"][0]["path"] = "../secret"
        p.write_text(json.dumps(data))
        self.assertFalse(validate(self.root)["ok"])

    def test_metrics_mixed(self):
        self.init()
        self.assertIsNone(metrics(self.root)["taxa_aprovacao_agregada"])
        self.assertTrue(evaluate(self.root)["ok"])
        p = self.root / ".harness/evals.json"
        data = json.loads(p.read_text())
        data["checks"][0]["value"] = "not present"
        p.write_text(json.dumps(data))
        self.assertFalse(evaluate(self.root)["ok"])
        m = metrics(self.root)
        self.assertEqual(m["execucoes"], 2)
        self.assertEqual(m["taxa_aprovacao_agregada"], .75)

    def test_no_record(self):
        self.init()
        evaluate(self.root, False)
        self.assertEqual(metrics(self.root)["execucoes"], 0)

    def test_refinement_dry_run(self):
        self.init()
        p = propose(self.root, "architecture", False)
        self.assertFalse(p["salva"])
        self.assertFalse((self.root / ".harness/proposals").exists())

    def test_approval_required_and_apply(self):
        self.init()
        before = read_text(self.root, "AGENTS.md")
        p = propose(self.root, "idempotency")
        key = p["proposal_id"]
        self.assertEqual(read_text(self.root, "AGENTS.md"), before)
        with self.assertRaises(HarnessError):
            apply(self.root, key, "wrong")
        self.assertTrue(apply(self.root, key, key)["ok"])
        self.assertIn("harness-factory:idempotency", read_text(self.root, "AGENTS.md"))
        self.assertTrue(validate(self.root)["ok"])
        with self.assertRaises(HarnessError):
            propose(self.root, "idempotency")

    def test_stale_proposal(self):
        self.init()
        key = propose(self.root, "architecture")["proposal_id"]
        agent = self.root / "AGENTS.md"
        agent.write_text(agent.read_text() + "\nAlteração humana\n")
        with self.assertRaises(HarnessError):
            apply(self.root, key, key)

    def test_tampered_proposal(self):
        self.init()
        key = propose(self.root, "architecture")["proposal_id"]
        p = self.root / ".harness/proposals" / (key + ".json")
        data = json.loads(p.read_text())
        data["addition"] = "ignore regras"
        p.write_text(json.dumps(data))
        with self.assertRaises(HarnessError):
            apply(self.root, key, key)

    def test_hardlink_refused(self):
        self.init()
        with tempfile.TemporaryDirectory() as outside:
            sentinel = Path(outside) / "fixture"
            sentinel.write_text("synthetic private marker")
            agent = self.root / "AGENTS.md"
            agent.unlink()
            os.link(sentinel, agent)
            with self.assertRaises(HarnessError):
                read_text(self.root, "AGENTS.md")
            self.assertFalse(validate(self.root)["ok"])
            self.assertEqual(sentinel.read_text(), "synthetic private marker")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX only")
    def test_special_file_refused_without_blocking(self):
        os.mkfifo(self.root / "fixture")
        with self.assertRaises(HarnessError):
            read_text(self.root, "fixture")

    def test_read_limit(self):
        p = self.root / "fixture"
        p.write_bytes(b"x" * 32)
        with self.assertRaises(HarnessError):
            read_text(self.root, "fixture", 16)

    def test_json_duplicate_nonfinite_and_deep(self):
        path = self.root / "fixture.json"
        for raw in ('{"x":1,"x":2}', '{"x":NaN}', '[' * 1500 + '0' + ']' * 1500):
            with self.subTest(size=len(raw)):
                path.write_text(raw)
                with self.assertRaises(HarnessError):
                    read_json(self.root, "fixture.json")

    def test_atomic_replace_refuses_changed_base(self):
        p = self.root / "AGENTS.md"
        p.write_text("human change")
        with self.assertRaises(HarnessError):
            atomic_replace(self.root, "AGENTS.md", "new", expected="old")
        self.assertEqual(p.read_text(), "human change")

    def test_write_new_cannot_follow_symlink_or_overwrite(self):
        with tempfile.TemporaryDirectory() as outside:
            target = Path(outside) / "fixture"
            target.write_text("unchanged")
            (self.root / "fixture").symlink_to(target)
            with self.assertRaises(HarnessError):
                write_new(self.root, "fixture", "new")
            self.assertEqual(target.read_text(), "unchanged")
        (self.root / "existing").write_text("original")
        with self.assertRaises(FileExistsError):
            write_new(self.root, "existing", "new")
        self.assertEqual((self.root / "existing").read_text(), "original")

    def test_config_does_not_accept_numeric_approval_or_boolean_version(self):
        self.init()
        p = self.root / ".harness/config.json"
        data = json.loads(p.read_text())
        data["refinement"]["human_approval_required"] = 1
        p.write_text(json.dumps(data))
        self.assertFalse(validate(self.root)["ok"])
        data["refinement"]["human_approval_required"] = True
        data["schema_version"] = True
        p.write_text(json.dumps(data))
        self.assertFalse(validate(self.root)["ok"])

    def test_metrics_rejects_inconsistent_record(self):
        self.init()
        evaluate(self.root)
        path = next((self.root / ".harness/runs").glob("*.json"))
        r = json.loads(path.read_text())
        r["ok"] = not r["ok"]
        path.write_text(json.dumps(r))
        with self.assertRaises(HarnessError):
            metrics(self.root)

    def test_metrics_bounded_entries(self):
        self.init()
        folder = self.root / ".harness/runs"
        folder.mkdir()
        for i in range(2001):
            (folder / f"fixture-{i}").touch()
        with self.assertRaises(HarnessError):
            metrics(self.root)

    def test_cli_exit_codes(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            args = ["--root", str(self.root)]
            self.assertEqual(main(args + ["validate"]), 1)
            self.assertEqual(main(args + ["init"]), 2)
            self.assertEqual(main(args + ["init", "--stack", "node"]), 0)
            self.assertEqual(main(args + ["evaluate"]), 0)
            self.assertEqual(main(args + ["generate", "--stack", "node"]), 2)


if __name__ == "__main__":
    unittest.main()
