import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
import uuid

SKILL = pathlib.Path(__file__).resolve().parents[1]
BUILDER = SKILL / "scripts" / "build_bundle.py"

WORKFLOW = """schema_version: 2
id: REPLACE_WITH_ENTRY_ID
name: sample
agents:
  worker: {version: 1}
deliverables:
  report: {version: 1}
  verdict: {version: 1}
entry: write
nodes:
  write:
    type: agent
    label: Write the report
    agent: worker
    runtime: {harness: claude-code}
    produces: [report]
    next: check
  check:
    type: inline
    run:
      script: |
        printf '%s' "$SHEPHERD__REPORT" > /dev/null
        printf '{"result":"pass"}' > "$SHEPHERD_OUT/verdict.json"
    consumes: {report: write}
    produces: [verdict]
    next: done
  done:
    type: end
"""

PAIRED_WORKFLOW = """schema_version: 2
id: REPLACE_WITH_ENTRY_ID
name: paired
agents:
  worker: {version: 1}
  critic: {version: 1}
deliverables:
  report: {version: 1}
  review_verdict: {version: 1}
  record: {version: 1}
outputs: [report, review_verdict, record]
entry: write
nodes:
  write:
    type: agent
    agent: worker
    runtime: {harness: claude-code, model: claude-sonnet-5-5}
    pair:
      interview:
        agent: critic
        runtime: {harness: codex}
        max_rounds: 3
        transcript: record
      review:
        agent: critic
        runtime: {harness: claude-code, model: claude-opus-5-5}
        max_rounds: 2
        verdict: review_verdict
      guard: {agent: critic, runtime: {harness: claude-code}}
    produces: [report, review_verdict, record]
    next: done
  done:
    type: end
"""

KEPT_ID = "0b0f8f0e-5a53-4a0a-9d5c-0c9d5f6f7a11"
STYLES_WORKFLOW = f"""schema_version: 2
id: REPLACE_WITH_ENTRY_ID
name: styles
entry: plan
nodes:   # every way to write a node
  # a comment before the first node
  plan:
    # a comment before the first key
    type: inline
    run:
      script: |
        id: not a key of the node
    produces:
    - items
    next: fan
  fan:
    type: dynamic_group
    template:
      type: agent
      agent: worker
    next: route
  small: {{type: dynamic_group, template: {{type: inline, run: {{script: "a, id: b"}}}}, next: route}}
  route:
    type: switch
    routes: {{id: done, 'it''s': redo}}
  done: {{type: end}}
  wide: {{
    type: end,  # it's a comment
    label: "}}"
  }}
  kept:
    type: cancel
    id: {KEPT_ID}
  kept_flow: {{type: cancel, "id": "{KEPT_ID[:-1]}2"}}
reworks:
  redo: {{resume_from: plan, max_reworks: 1, on_exhausted: kept}}
"""


class BuildBundleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = pathlib.Path(temp.name)
        self.root = self.base / "source"
        self.write("workflow.yml", WORKFLOW)
        self.write("agents/worker/1/agent.yml",
                   "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: worker\nprompt: {sha256: " + "0" * 64 + "}\n")
        self.write("agents/worker/1/prompt.md", "Write `report`: a short report. Café.\n")
        self.write("deliverables/report/1.yml",
                   "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: report\nformat: markdown\n")
        self.write("deliverables/verdict/1.yml",
                   "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: verdict\nformat: json\nfields:\n"
                   "  result: {type: string, required: true, enum: [pass, fail]}\n")

    def write(self, relative, text):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_builder(self, *extra):
        return subprocess.run([sys.executable, str(BUILDER), str(self.root), *extra],
                              capture_output=True, text=True, encoding="utf-8", check=False)

    def test_builds_a_schema_3_bundle_and_an_identical_validation_copy(self):
        copy = self.base / "copy"
        result = self.run_builder("--validate-copy", str(copy))
        self.assertEqual(result.returncode, 0, result.stderr)
        bundle = json.loads(result.stdout)
        self.assertEqual(bundle["kind"], "cattlepen.workflow")
        self.assertEqual(bundle["schema_version"], 3)
        self.assertEqual(bundle["editor_state"], {"schema": 2, "nodes": {}, "groups": {}, "reroutes": {}})
        agent = bundle["dependencies"]["agents"][0]
        deliverables = bundle["dependencies"]["deliverables"]
        ids = [bundle["workflow"]["definition_id"], agent["definition_id"]] + [d["definition_id"] for d in deliverables]
        self.assertEqual(len(set(ids)), 4)
        for value in ids:
            uuid.UUID(value)
        self.assertIn("id: " + bundle["workflow"]["definition_id"] + "\n", bundle["declaration"])
        self.assertEqual(agent["declaration"].count("prompt:"), 1)
        self.assertIn(hashlib.sha256(agent["prompt"].encode("utf-8")).hexdigest(), agent["declaration"])
        self.assertEqual(sorted((b["kind"], b["name"]) for b in bundle["workflow"]["bindings"]),
                         [("agent", "worker"), ("deliverable", "report"), ("deliverable", "verdict")])
        for binding in bundle["workflow"]["bindings"]:
            self.assertEqual(binding["revision"], 0)
        expected = {"workflow.yml": bundle["declaration"],
                    "agents/worker/1/agent.yml": agent["declaration"],
                    "agents/worker/1/prompt.md": agent["prompt"]}
        for item in deliverables:
            expected[f"deliverables/{item['name']}/1.yml"] = item["declaration"]
        for relative, content in expected.items():
            self.assertEqual((copy / relative).read_bytes(), content.encode("utf-8"))

    def test_prefix_renames_references_scripts_and_backticked_prompt_names(self):
        result = self.run_builder("--prefix", "acme_")
        self.assertEqual(result.returncode, 0, result.stderr)
        bundle = json.loads(result.stdout)
        workflow = bundle["declaration"]
        self.assertIn("name: acme_sample\n", workflow)
        self.assertIn("  acme_worker: {version: 1}\n", workflow)
        self.assertIn('"$SHEPHERD__ACME_REPORT"', workflow)
        self.assertIn('"$SHEPHERD_OUT/acme_verdict.json"', workflow)
        self.assertIn("consumes: {acme_report: write}", workflow)
        self.assertIn("label: Write the report\n", workflow)
        agent = bundle["dependencies"]["agents"][0]
        self.assertEqual(agent["name"], "acme_worker")
        self.assertIn("Write `acme_report`:", agent["prompt"])
        self.assertEqual(sorted(d["name"] for d in bundle["dependencies"]["deliverables"]),
                         ["acme_report", "acme_verdict"])

    def test_prefix_refuses_a_name_that_is_also_a_field_name(self):
        self.write("deliverables/verdict/1.yml",
                   "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: verdict\nformat: json\nfields:\n"
                   "  report: {type: string, required: true}\n")
        result = self.run_builder("--prefix", "acme_")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("cannot rename 'report'", result.stderr)

    def test_prefix_on_a_paired_workflow_renames_partner_references_and_refuses_a_pair_key_name(self):
        self.write("workflow.yml", PAIRED_WORKFLOW)
        self.write("deliverables/record/1.yml",
                   "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: record\nformat: markdown\n"
                   "fields:\n  outcome: {type: string, required: true, enum: [answered, needs_owner]}\n"
                   "  rounds: {type: int, required: true}\n")
        self.write("agents/critic/1/agent.yml", "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: critic\n")
        self.write("agents/critic/1/prompt.md", "You review the work.\n")
        (self.root / "deliverables/verdict").rename(self.root / "deliverables/review_verdict")
        self.write("deliverables/review_verdict/1.yml",
                   "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: review_verdict\nformat: json\n")
        result = self.run_builder("--prefix", "acme_")
        self.assertEqual(result.returncode, 0, result.stderr)
        workflow = json.loads(result.stdout)["declaration"]
        self.assertIn("    pair:\n      interview:\n        agent: acme_critic\n", workflow)
        self.assertIn("        transcript: acme_record\n      review:\n        agent: acme_critic\n", workflow)
        self.assertIn("        max_rounds: 2\n        verdict: acme_review_verdict\n", workflow)
        self.assertIn("      guard: {agent: acme_critic, runtime: {harness: claude-code}}\n", workflow)

        previous = "report"
        for name in ("review", "interview", "transcript"):
            with self.subTest(name=name):
                self.write("workflow.yml", PAIRED_WORKFLOW.replace("report", name))
                (self.root / "deliverables" / previous).rename(self.root / "deliverables" / name)
                previous = name
                self.write(f"deliverables/{name}/1.yml",
                           f"schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: {name}\nformat: markdown\n")
                copy = self.base / ("copy_" + name)
                result = self.run_builder("--prefix", "acme_", "--validate-copy", str(copy))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn(f"cannot rename '{name}'", result.stderr)
                self.assertFalse(copy.exists())

    def declaration(self, workflow, *extra):
        self.write("workflow.yml", workflow)
        result = self.run_builder(*extra)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["declaration"]

    def without_dependencies(self):
        for folder in ("agents", "deliverables"):
            (self.root / folder).rename(self.base / folder)

    def test_writes_an_id_for_every_node_template_and_rework_that_has_none(self):
        self.without_dependencies()
        built = self.declaration(STYLES_WORKFLOW)
        ids = re.findall(r"""^ +id: ([0-9a-f-]{36})$|\{\s*id: ([0-9a-f-]{36}), """, built, re.M)
        ids = [block or flow for block, flow in ids]
        # plan, fan, its template, small, its template, route, done, wide, redo, and the kept block id
        self.assertEqual(len(ids), 10)
        self.assertEqual(len(set(ids)), 10)
        self.assertIn(f"    type: cancel\n    id: {KEPT_ID}\n", built)
        self.assertIn(f'  kept_flow: {{type: cancel, "id": "{KEPT_ID[:-1]}2"}}\n', built)
        self.assertRegex(built, r"  plan:\n    # a comment before the first key\n    id: \S{36}\n    type: inline\n")
        self.assertRegex(built, r"    template:\n      id: \S{36}\n      type: agent\n")
        self.assertRegex(built, r"  small: \{id: \S{36}, type: dynamic_group, template: \{id: \S{36}, type: inline, ")
        # Nothing else in the document changed.
        written = [ident for ident in ids if ident != KEPT_ID]
        restored = built
        for ident in written:
            restored = re.sub(r"(?m)^ +id: " + ident + r"\n|id: " + ident + ", ", "", restored)
        restored = re.sub(r"(?m)^id: .*$", "id: REPLACE_WITH_ENTRY_ID", restored)
        self.assertEqual(restored, STYLES_WORKFLOW)

    def test_every_build_mints_its_own_ids_and_a_source_with_ids_stays_as_it_is(self):
        first, second = self.declaration(WORKFLOW), self.declaration(WORKFLOW)
        found = [set(re.findall(r"id: (\S{36})", text)) for text in (first, second)]
        self.assertEqual([len(ids) for ids in found], [4, 4])
        self.assertFalse(found[0] & found[1])
        self.assertEqual(self.declaration(first), first)

    def test_refuses_an_id_that_is_no_uuid_and_a_node_it_cannot_read(self):
        for workflow, message in (
            (WORKFLOW.replace("    type: end\n", "    type: end\n    id: REPLACE_WITH_ENTRY_ID\n"),
             "the `id` of nodes.done is 'REPLACE_WITH_ENTRY_ID', not a UUID"),
            (WORKFLOW + "  other: *done\n", "write nodes.other as a block"),
            (WORKFLOW + "  other: {type: end\n", "is not closed"),
            (WORKFLOW.replace("nodes:\n", "nodes: {}\n").replace("nodes: {}", "nodes: {a: {type: end}}"),
             "write `nodes:` as a block"),
        ):
            with self.subTest(message=message):
                self.write("workflow.yml", workflow)
                result = self.run_builder()
                self.assertEqual((result.returncode, result.stdout), (1, ""))
                self.assertIn(message, result.stderr)

    def test_refuses_two_versions_of_one_dependency(self):
        self.write("deliverables/report/2.yml", "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: report\n")
        result = self.run_builder()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("select exactly one version", result.stderr)

    def test_refuses_a_pin_that_disagrees_with_the_directory_and_writes_nothing(self):
        (self.root / "agents/worker/1").rename(self.root / "agents/worker/2")
        copy = self.base / "copy"
        result = self.run_builder("--validate-copy", str(copy))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("pins version 1", result.stderr)
        self.assertFalse(copy.exists())

    def test_refuses_an_unpinned_dependency(self):
        self.write("deliverables/extra/1.yml", "schema_version: 1\nid: REPLACE_WITH_ENTRY_ID\nname: extra\n")
        result = self.run_builder()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("present but not pinned ['extra']", result.stderr)

    def test_every_shipped_example_builds(self):
        for example in sorted((SKILL / "examples").iterdir()):
            if not (example / "workflow.yml").is_file():
                continue
            for prefix in ("", "acme_"):
                with self.subTest(example=example.name, prefix=prefix):
                    result = subprocess.run([sys.executable, str(BUILDER), str(example), "--prefix", prefix],
                                            capture_output=True, text=True, encoding="utf-8", check=False)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout)["workflow"]["name"], prefix + example.name)


if __name__ == "__main__":
    unittest.main()
