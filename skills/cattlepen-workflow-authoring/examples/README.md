# Example bundles

Four complete workflows in the source layout that `scripts/build_bundle.py` reads. Each of the first
three was built with that script, previewed with no diagnostic, imported, published through a
publication plan, and checked clean by `shepherd validate`, both as source and as published. These
three have not been run end to end; a different workflow of the same shape as `proposal_review`
(agent, gate, switch, rework) completed a run on a test installation. The fourth, `paired_change`, was
built with the script and checked clean by an unreleased build of the runner's `shepherd validate`,
with and without `--prefix`; it was never imported, published or run, because no released Cattlepen
server carried partners when it was written. The prerequisites below are what a run needs.

| example | shape | needs at run time |
|---|---|---|
| `proposal_review` | agent writes a proposal, the owner approves or rejects it, a reject sends the note back (bounded rework), exhaustion stops the run | a repository the agent can read; a `brief` input file |
| `code_change` | plan, implement, inline lint and test, review, inline commit and pull request (it commits tracked edits and the new files the developer lists in `change.files`, never untracked build output); a failing check and a reviewer's `rework` both route into one rework; exhaustion goes to an owner gate | `scripts/check.sh` in the repository, `jq` and an authenticated `gh` on the runner, an `origin` remote the runner can push to; a `task` input file |
| `staged_build` | design and design review (one rework), build an html page and play-test it (a second rework), the owner plays it | a headless browser on the runner for the builder and the tester; a `concept` input file |
| `paired_change` | one developer node with four compatible partners including an adviser it may ask, a reviewer that can send the work back (its verdict routed by a switch: a pass goes on to commit and open a pull request, anything else to an owner gate), a guard on its tool calls and a watcher that leaves it notes; the four partner agents are starters, each with one section marked `FILL IN BEFORE PUBLISHING` for the project's rules | a server and a runner that support partners, the developer on `claude-code` or `codex` (a guard and a watcher sit beside no other executor, and a runner on Windows declines them beside `codex`); `jq` and an authenticated `gh` on the runner, an `origin` remote the runner can push to; a `task` input file; the four starters filled in |

Layout:

```text
<example>/
  workflow.yml                         workflow document, schema 2, id REPLACE_WITH_ENTRY_ID
  agents/<name>/<version>/agent.yml    agent document, schema 1 (the script adds the prompt hash)
  agents/<name>/<version>/prompt.md    the prompt text
  deliverables/<name>/<version>.yml    deliverable document, schema 1
```

Build a bundle (Python 3.10 or newer, standard library only):

```sh
python3 scripts/build_bundle.py examples/proposal_review --prefix acme_ \
  --validate-copy /tmp/acme-proposal > /tmp/acme-proposal.json
shepherd validate /tmp/acme-proposal     # only where the runner CLI is installed
```

`--prefix` renames the workflow and every agent and deliverable it defines, including the names
inline scripts read and write, so the import creates new entries instead of colliding with entries
already in the library. Always pass one that names your workflow: the example names (`task`,
`change`, `review`) are generic, and the library is shared by the whole account. Then follow "Path A"
in `../references/mcp-tools.md`: preview, import, lay the graph out, and publish through the
publication plan. The examples carry no node ids: the script writes them into the bundle.

When a workflow uses any `pair` mode, `--prefix` protects the keys of every partner mode.
For example, a deliverable named `transcript` or an agent named `interview` would be ambiguous.
Use a specific name such as `design_record` or `research_interviewer` before applying the prefix.
Without `--prefix`, these names stay unchanged.

Adapt before use: the runtimes (read the harness and model catalogs first), the prompts, and in
`code_change` the check command and the push and pull-request steps. The examples work in the run's
own repository; a workflow that reads another repository of the project takes its path from
`readonly_repositories` (see `../references/runtime-contract.md`).
