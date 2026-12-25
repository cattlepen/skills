# Confirming a result where it lands

Open this in step 8. A run's `completed` status says the workflow reached its end node. It does not say that
the change exists where the person needs it. Confirm that before you mark a task delivered or start a task
that depends on it.

## What the run itself leaves

- **Deliverables.** Each `node_completed` event carries `payload.deliverables`, a list of
  `{name, value}`: a JSON object for a json deliverable, the text for a markdown one. Seen: a 2.3 KB
  markdown proposal as one string; a review gate's `{"decision": "approve", "note": null}`. When work was
  sent back, the same node completes again with a higher `iteration`; the last one on the path to the end
  is the final one.
- **What a node's partners left open.** An agent node with partners can complete even when its review did not pass or its guard denied part of the
  work, and
  its partners' questions were not answered during the run. Before you call the work delivered, read
  what they left: the review's verdict deliverable when the workflow names one (`outcome` `ship` or
  `minor_only` passed; `round_cap`, `needs_person` or `partner_unavailable` did not; `findings` still
  open; `questions`, each a point with two readings; when a verdict did not fit its bound even with its
  longest texts cut, whole entries were left out, and the last kept finding's `evidence`, or the last
  kept question's `point` when no finding was kept, ends with how many), else the node's last
  `node_event` of `kind`
  `verdict`, whose message lists the open findings and the questions; the adviser's questions in its
  `advice` notes; and each `node_event` of `kind` `deny`, a call a guard denied, which did not run (the
  agent says in its result what it left out because of it, or that it stopped). A `deny` with `guard:
  runner` comes from the runner's own guard, which its operator may have turned on for every node, also
  one that declares no partner (or, while that guard is on, from a call blocked before any guard
  decided). A watcher's `note` events are what it told the agent; they need no answer. Put the open findings, the questions and what was left out in front of the person with the
  result: they are decisions the run left to the task's owner. Where the run went from there shows in
  `branch_routed`.
- **Interview evidence.** For `pair.interview` read the transcript named in the declaration
  alongside the executor's result. In `node_completed`, find the entry with that name in
  `payload.deliverables` for the relevant node, iteration and attempt. Its `value` is Markdown.
  Read the runner's `Outcome` and `Rounds` lines above the first round. Quoted model text
  can contain similar words. If the event has a `$truncated` marker with `$sha256`, use
  `describe_api_operation` and `read_api_operation` for `GET /runs/{id}/deliverables/{sha256}`
  with the run ID and that digest. Decode `body_base64` to read the full UTF-8 text. A marker
  without the text is inconclusive, including `$unavailable` or `$truncated` without a digest.
  Inside the workflow a downstream node can read the structured `outcome` and `rounds`.
  Check the original answers, their basis and any `needs_owner` items against the decisions
  recorded later. Count the respondent under role `interview`.
  Only an explicit escalation or gate asks for a human reply.
- **Tokens.** Each `node_completed` carries the node's tokens, every agent of the node together, and on
  an agent node `usage_by_role` with one share per role (`executor`, a partner's mode, `guard` for a
  guard's decisions and `watch` for a watcher's wakes, and `runner_guard` for the runner's own guard),
  harness and model (`watching.md`). Use it when the person asks what a partner cost.
- **Result files.** `get_run` returns `result_files`. They expire with the project's file retention
  (`file_retention_days` on `get_project`); a reference does not keep the bytes alive.
- **Nothing on the runner.** As soon as a successful run has reported its end, the runner deletes the run's
  working directory. Whatever the workflow did not deliver, push or publish is gone.
- **A deleted workflow.** When `get_run` shows `summary_only: true`, the run's workflow was deleted: only
  the summary and the files remain, and its events and waits cannot be read.

## Where a change is meant to land

Read the published declaration, `get_declaration(kind="workflows", entry_id=<workflow id>,
version=<version>)`, with the version from `get_run`. It shows whether a script node pushes a branch, opens a
pull request, or whether the run ends at deliverables someone applies by hand. That decides what to check:

- **A pull request or a pushed branch.** Find it in the run: a deliverable may carry its URL or branch
  name, and a script node's `node_event` rows (`payload.payload.kind` `run`) carry the script's output. Read its state with your own tools, for example GitHub's `gh pr view <url> --json
  state,mergedAt,baseRefName` or `git fetch` followed by `git log origin/<base branch>`. Delivered means
  merged into the intended base branch. An open pull request is waiting on review: report it as waiting on
  the person; merging into a default branch is their call unless they said otherwise.
- **Deliverables only.** Read the values and check them against the task's expected result. A report that
  merely says "pass" is not evidence of what was checked.
- **An outside system** (a ticket, a document, a deployment). Check there, with the person's own tools,
  that the item exists.

A published workflow pins each agent and deliverable as `{version, id, sha256}`. That `id` is the id of
the version, not of the library entry, and `get_declaration` answers 404 for it: read a pinned document
with `get_doc{sha256: <the pin's sha256>}`, or find its entry id with `search_library{kind, q: <name>}`
and call `get_declaration{kind, entry_id, version}`.

## Record the evidence

In the state file, next to the task: the run id, the evidence (pull request URL and merge commit, or the
deliverable names you read) and when you read it. Start a dependent task only after its dependency's
evidence says its change is on the branch the dependent run starts from. When the workflow leaves the change
only in a pull request, a branch or a deliverable, that never happens by itself: the dependent task waits for
the person to merge (or for your merge, with their word), or you report that the chain cannot continue as it
is. Starting it anyway gives it a tree without the change it needs. If the evidence contradicts the run (the
run completed but no pull request exists, or it was closed unmerged), the task is not delivered: read the
run's last events, then retry or report.
