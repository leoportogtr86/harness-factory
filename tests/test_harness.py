import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from harness_factory.cli import main
from harness_factory.generate import generate, scan, STACKS
from harness_factory.evaluate import validate, evaluate, metrics
from harness_factory.refine import propose, apply
from harness_factory.project import HarnessError, read_text, safe_path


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
