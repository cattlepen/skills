# Code reference

Every code below is copied from the server's or the runner's source, or from a reply on a test installation.
**M** marks a code seen in a reply there; the others are read from source. Messages are templates: `<x>` is
filled in. Use this page to look a code up; the symptom pages say what to do about the common ones.

What this page says about partners (an agent node's `pair`) and the runner's own guard was written on
2026-11-22 from unreleased versions of Cattlepen and the runner, brought up to date with the runner on
2026-11-24, and was checked against no running installation.

## 1. Server diagnostics (save, `validate_workflow`, publish, publication plan)

Shape: `{code, path, message, severity}`; `severity` is `error` (blocks publishing) or `warning`.
When they run:

- **On save** (`save_authoring`, `apply_workflow_operations`): parsing and field rules, then graph rules.
  No pin lookup and no checks across documents, which is why an apply reply can say `[]` on a workflow that
  does not validate.
- **On validate, publish and plan:** all of the above plus pin resolution, then the checks that need the
  pinned documents (switch fields, bundle completeness). With draft bindings, validate checks the whole set
  a plan would publish, including the dependencies' own diagnostics.
- Each stage runs only when the earlier one has no error, so `pin.unresolved` and `switch.*` never appear
  next to structural errors.

### Any document

| code | sev | message | |
|---|---|---|---|
| `yaml.parse` | E | the parser's text: unknown key (it lists the allowed ones), wrong type, unknown variant, missing field; or `unknown node type "<t>" (expected agent, dynamic_group, inline, switch, human_gate, end or cancel)` | M |
| `doc.too-large` | E | `document is <n> bytes; the limit is 1048576 bytes` | |
| `doc.unsupported-schema-version` | E | `unsupported workflow schema_version <n> (supported: 2)`; agents and deliverables: `(supported: 1)` | |
| `doc.invalid-name` | E | `invalid workflow name "<n>"` / `invalid name "<k>"` (names are lowercase letters, digits and `_`, starting with a letter, at most 64 characters) | |
| `doc.id-mismatch` | E | `document id <doc> does not match <workflow\|agent\|deliverable> <id>` | |
| `doc.name-mismatch` | W | `document name "<n>" differs from <kind> name "<row>"; publishing adopts it` | |
| `doc.empty-draft` | E | `the draft has no declaration` | |

### Workflow: fields and links

| code | sev | message |
|---|---|---|
| `name.collision` | E | `"<k>" names both a node and a rework` |
| `pin.invalid-version` | E | `"<k>" pins version <v> (versions run from 1 to 32767)` |
| `node.duplicate-id` | E | `id <uuid> is already used by node "<prev>"` |
| `node.missing-id` | W | `node has no id yet` (the editor refuses a new node without an id; an imported draft may lack them, and publishing mints the missing ones) |
| `link.unknown-node` | E | `entry names unknown node "<e>"`, `consumes from unknown node "<src>"`, `next names unknown node "<n>"`, `route targets unknown node or rework "<t>"`, `resume_from names unknown node "<n>"`, `on_exhausted names unknown node "<n>"`, `feedback names unknown node "<n>"` |
| `link.unknown-deliverable` | E | `"<d>" is not a pinned deliverable` (in `inputs`, `outputs`, `consumes`, `produces`, rework feedback) |
| `link.unknown-agent` | E | `"<a>" is not a pinned agent` |
| `input.duplicate` | E | `input names must be unique` |
| `input.undeclared-options` | E | `options must name a declared input` |
| `graph.undeclared-input` | E | `consumes "<d>" from $input, which the workflow does not declare among its inputs` |
| `graph.unconsumed-input` | W | `input "<d>" is consumed by no node` |
| `validate.optional-binding-unsupported` | E | `optional bindings are not supported for switch selectors or $input` |
| `pin.unused` | W | `agent "<k>" is pinned but never used` / `deliverable "<k>" is pinned but never used` (M) |
| `settings.legacy-field` | W | `settings.<f> is no longer used: each agent node names its own runtime, and the field is dropped on the next save` |

### Workflow: node rules

| code | sev | message |
|---|---|---|
| `agent.no-harness` | E | `agent node names no runtime harness` (M) |
| `agent.unknown-harness` | E | `unknown harness "<h>" (expected one of: claude-code, codex, cursor-cli, opencode)` |
| `agent.unknown-effort` | E | `effort "<e>" is not on the <harness> scale (<efforts>)` |
| `agent.effort-without-harness` | E | `` runtime sets `<field>` but names no harness to apply it to `` |
| `agent.invalid-model` | E | `model is 1 to 128 characters with no whitespace or control characters` |
| `agent.legacy-model` | W | `` the node-level `model` is no longer used: set `runtime` instead; the field is dropped on the next save `` |
| `agent.escalation-missing-max-rounds` | E | `` escalation declares no `max_rounds` `` |
| `agent.escalation-invalid-max-rounds` | E | `` escalation `max_rounds` is 0; a round budget starts at 1 `` |
| `agent.escalation-invalid-timeout` | E | `` escalation `timeout_s` is <t>; it is a finite number above zero `` |
| `agent.escalation-unknown-field` | E | `` unknown escalation field "<f>" (expected `max_rounds` or `timeout_s`) `` |
| `inline.run-empty` | E | `` inline run declares neither `profile` nor `script` `` |
| `inline.run-ambiguous` | E | `` inline run declares both `profile` and `script`; it carries exactly one `` |
| `inline.script-nul` | E | `script text carries an embedded NUL (U+0000), which cannot ride an argv argument` |
| `inline.script-too-large` | E | `script text is <n> bytes; must be under 131072 bytes (the per-argument argv limit)` |
| `gate.invalid-timeout` | E | `` human gate `timeout_s` is 0; a wait starts at 1 second, and `null` waits indefinitely `` |
| `switch.single-consume` | E | `a switch consumes exactly one deliverable` |
| `switch.empty-routes` | E | `a switch declares at least one route` |
| `dynamic-group.invalid-limit` | E | `limit must be positive` |
| `dynamic-group.invalid-source` | E | `for_each must name a node and a deliverable it produces` |
| `dynamic-group.invalid-template` | E | Use an agent or inline template. A human gate can parse but fails bundle validation. |
| `dynamic-group.template-control` | E | `template must not carry next` |
| `rework.resume-not-agent` | E | `resume_from must name an agent node, "<n>" is <type>` |
| `rework.feedback-not-produced` | E | `node "<n>" does not produce "<d>"` |
| `rework.missing-budget` | E | `rework has no max_reworks and settings.max_rework_iterations is not set` |

### Workflow: partners (`pair` on an agent node)

Reported at `nodes.<name>.pair.<mode>...`, or `nodes.<group>.template.pair.<mode>...` for a dynamic
group's agent template. The fix for each is in the authoring skill's `references/dialect.md`, "Common
server diagnostics".

| code | sev | path | message |
|---|---|---|---|
| `pair.missing-transcript` | E | `<node>.pair.interview` | ``the `interview` partner declares no `transcript` `` |
| `pair.transcript-not-produced` | E | `<node>.pair.interview.transcript` | ``the interview transcript "<name>" is not among the node's `produces` `` |
| `pair.transcript-conflict` | E | `<node>.pair.interview.transcript` | `the interview transcript "<name>" is also the review partner's verdict; the runner writes the transcript, so it is no other output's` |
| `pair.mode-conflict` | E | `<node>.pair.interview` | ``a node takes an `interview` partner or an `advise` partner, not both: each directs who answers the executor's questions and when it goes on`` |
| `pair.transcript-shape` | E | `<node>.pair.interview.transcript` | `the interview transcript "<name>" <defect>; a transcript is format: markdown with no sections and exactly the required fields outcome (string, enum [answered, needs_owner]) and rounds (int)` |
| `pair.unknown-mode` | E | `<node>.pair.<key>` | ``unknown partner mode "<key>" (expected `advise`, `review`, `guard`, `watch` or `interview`)`` |
| `pair.unknown-field` | E | `<node>.pair.<mode>.<field>` | ``a `<mode>` partner takes no field "<field>"`` |
| `pair.missing-bound` | E | `<node>.pair.<mode>` (absent), `<node>.pair.<mode>.<field>` (0) | ``the `<mode>` partner declares no `<field>` `` / ``the `<mode>` partner's `<field>` is 0; a bound starts at 1`` |
| `pair.harness-unsupported` | E | `<node>.pair.<mode>.runtime.harness` | ``the `<mode>` partner runs on <harness>; a partner runs on claude-code or codex`` |
| `pair.harness-unsupported` | E | `<node>.pair.<mode>` | ``a `<mode>` partner sits only on an executor running on claude-code or codex; this node runs on <harness>`` (`guard` and `watch` only) |
| `pair.verdict-not-produced` | E | `<node>.pair.review.verdict` | ``the review verdict "<d>" is not among the node's `produces` `` |
| `pair.same-model` | W | `<node>.pair.review.runtime` | `the review partner runs on the executor's own harness and model; a reviewer no stronger than the executor finds few of its defects` (also when both name no model) |

A partner also draws codes of the node rules, at its own path: `link.unknown-agent` at
`<node>.pair.<mode>.agent` (its agent is not pinned, or it names none), and `agent.no-harness`
(``the `<mode>` partner names no runtime harness``), `agent.effort-without-harness`,
`agent.unknown-harness`, `agent.unknown-effort` and `agent.invalid-model` at
`<node>.pair.<mode>.runtime.<field>`, judged against the partner's own harness. A runtime whose harness
is missing or unknown draws only its `agent.*` code, never `pair.harness-unsupported` as well, and a
reviewer on the executor's own unknown harness draws no `pair.same-model`. A
partner's type error (a negative or non-integer bound, a mode that is not a mapping, an unknown key in
its `runtime`) is `yaml.parse`.

### Workflow: graph rules

| code | sev | message |
|---|---|---|
| `graph.entry-terminal` | E | `entry "<e>" is a terminal node` |
| `graph.unreachable-node` | E | `node "<k>" is not reachable from entry` (M) |
| `graph.unreachable-rework` | E | `no reachable switch routes into rework "<k>"` (M) |
| `graph.no-success-path` | W | `no end node is reachable — every run can only cancel or halt` |
| `graph.cycle` | E | `cycle through "<t>" — loops are only expressible as reworks` |
| `graph.unconsumed-deliverable` | W | `"<d>" produced by "<p>" is never consumed` (M) |
| `graph.binding-not-dominated` | E | `"<c>" cannot consume from itself` / `"<c>" is reachable without "<src>" having run — the binding is not guaranteed on every path` |
| `graph.unproduced-output` | E | `output "<d>" is produced by no node` |
| `graph.output-not-dominated` | E | `end node "<end>" is reachable without "<d>" having been produced — the output is not promised on every success path` |
| `rework.shared-head` | E | `reworks "<a>" and "<b>" share resume_from "<n>"` |
| `rework.trigger-not-downstream` | E | `switch "<s>" routes into "<k>" but is not reachable from resume_from "<n>"` |
| `rework.feedback-not-dominated` | E | `trigger "<s>" is reachable without feedback producer "<n>" having run` |
| `rework.overlap` | E | `reworks "<a>" and "<b>" overlap at node "<n>" — loops may not nest or share nodes` |

### Workflow: pins and pinned documents (validate, publish and plan only)

| code | sev | message |
|---|---|---|
| `pin.unresolved` | E | `no published version <v> of <agent\|deliverable> "<k>"` (M) |
| `pin.out-of-scope` | E | `<agent\|deliverable> "<k>" belongs to a project; an account-wide workflow cannot pin it` |
| `bundle.missing-agent-doc` / `bundle.missing-deliverable-doc` | E | `no agent document provided for pinned agent "<k>"` / `no deliverable document provided for pinned deliverable "<k>"` |
| `bundle.unpinned-doc` | E | `agent document "<k>" was provided but is not pinned` (import preview) |
| `switch.unknown-field` | E | `deliverable "<d>" has no field "<f>"` |
| `switch.field-not-enum` | E | `field "<f>" of "<d>" is not an enum string — a switch requires a closed value set` |
| `switch.unknown-route-value` | E | `"<v>" is not a value of <d>.<f> (values: <a, b>)` |
| `switch.unrouted-value` | E | `value "<v>" of <d>.<f> has no route — every value must be routed explicitly` (M) |
| `dynamic-group.invalid-field` | E | `for_each must select a required array of objects` |
| `dynamic-group.invalid-template` | E | `a dynamic group runs an agent or inline template` |
| `rework.span-crosses-map` | E | `move the dynamic group outside rework "<name>"` |

### Agent and deliverable documents

| code | sev | message |
|---|---|---|
| `agent.invalid-prompt-sha` | E | `prompt.sha256 must be 64 lowercase hex characters` |
| `agent.unknown-prompt` | E | `prompt doc <sha> is not stored` (publish only) |
| `deliverable.format-mismatch` | E | `document format <stated> does not match deliverable format <held>` |
| `deliverable.fields-on-html` | E | `an html deliverable is a whole document with no front matter, so it declares no fields` |
| `deliverable.sections-on-non-markdown` | E | `sections describe a markdown outline and are only valid on markdown deliverables` |
| `section.empty-title` | E | `a section needs a title — it is the heading text` |
| `section.level-out-of-range` | E | `heading level <n> is outside 1..=6` |
| `section.level-skipped` | E | `<###> cannot follow <#> — an outline deepens one level at a time` |
| `section.duplicate-title` | E | `duplicate top-level section title "<t>"` / `duplicate section title "<t>" under "<parent>"` |
| `field.invalid-name` | E | `invalid field name "<n>"` |
| `field.enum-on-non-string` | E | `enum is only valid on string fields` |
| `field.empty-enum` | E | `enum must list at least one value` |
| `field.duplicate-enum-value` | E | `duplicate enum value "<v>"` |
| `field.items-on-non-array` / `field.items-missing` | E | `items is only valid on array fields` / `array fields must declare items` |
| `field.fields-on-non-object` / `field.fields-missing` | E | `fields is only valid on object fields` / `object fields must declare fields` |

## 2. Version launchability (`list_versions`)

`launchable` is true when the published declaration has no runtime error. `launch_diagnostics` can hold only
`agent.no-harness`, `agent.effort-without-harness`, `agent.unknown-harness`, `agent.unknown-effort` and
`agent.invalid-model`, at a node's runtime or at a partner's (`<node>.pair.<mode>.runtime.<field>`), and
`pair.harness-unsupported`; the path names the partner's mode. The other `pair.*` errors refuse publishing
and are not checked again here. A draft always reads `launchable: false`. Nothing else is checked: six workflows that
the runner refuses all read `launchable: true` (M).

## 3. Task level

### `launch_problem` (on the task; only the first problem is reported)

| code | fields | meaning |
|---|---|---|
| `process_not_selected` | | the task has no workflow |
| `no_published_version` | | the workflow has no published version |
| `version_not_launchable` | `version, diagnostics` | the version the task would run has a runtime error (section 2), a partner's included |
| `version_missing` | `version` | the task is pinned to a version that no longer exists |
| `model_required` | `node_id, node_name, harness` | the harness needs a model and the node names none; never raised for a partner, whose two harnesses take a default model |
| `runner_revoked` | `runner_key_id` | the task is pinned to a runner key you can no longer see |
| `harness_disabled_on_runner` | `runner_key_id, runner_name, node_id, node_name, mode?, harness` | the pinned key does not enable that harness |
| `model_missing_on_runner` | the same plus `model` | the pinned key does not offer that model |
| `no_runner_supports` | `node_id, node_name, mode?, harness, model?` | no runner key you can use enables that harness or offers that model (M) |

It is computed over runner keys whether or not their runner is connected, and over the keys of whoever is
looking (for a queued task, of whoever queued it). `null` does not mean a runner is online. The runtimes are
checked node by node in document order, each node's own runtime first and then its partners' in byte order
of the mode name (`advise`, `guard`, `interview`, `review`, `watch`), each after the task's overrides. `mode` is present
when the runtime at fault is a partner's, and absent when it is the node's own. `launch_note:
{code: "sole_runner"}` is raised for a partner's model as for a node's.

### Override refusals (`POST /tasks`, `PATCH /tasks/{id}`)

A task overrides a node's runtime in `exec_overrides` (keyed by node id) and a partner's in
`partner_overrides` (keyed by node id, then mode); neither `create_task` nor `update_task` takes them, so
they are written through `mutate_api_operation`. Each override is checked against the version the task
launches when it is written, and nowhere else.

| code | status | fields | message (template) |
|---|---|---|---|
| `task.override_unknown_node` | 422 | `node_id, mode?` | `<id> is not an agent node of the version the task launches`; with `mode`: `` <id> is not an agent node of the version the task launches with a "<mode>" partner `` |
| `task.override_unknown_harness` | 422 | `node_id, harness, mode?` | `"<h>" is not a known harness` |
| `task.override_unknown_effort` | 422 | `node_id, effort, mode?` | `effort "<e>" is not on the <harness> scale` |
| `task.override_invalid_model` | 422 | `node_id, model, mode?` | `a model is 1 to 128 characters with no whitespace or control characters` |
| `task.override_harness_unsupported` | 422 | `node_id, mode, harness` | a partner override off the two partner harnesses: `a partner runs on claude-code or codex, not on <h>`; a node override that puts a node with a `guard` or `watch` partner on another harness (`mode` names the first such mode): `` a "<mode>" partner sits only on an executor running on claude-code or codex; the override runs the node on <h> `` |
| `task.launch_frozen` | 409 | | the task has a run pending, active or cancelling; no launch field (pin, runner, either override map, `repo`, `readonly_repos`) can change |

`mode` is present when the override is a partner's. A node override written while it was valid is not
checked again when the launched version later gains a `guard` or `watch` on that node; the runner then
declines the run (`dispatch.unresolvable`, section 5) when the override puts a guarded or watched node
on a harness other than `claude-code` or `codex`.

### Input readiness (`get_task_readiness` diagnostics)

| code | message |
|---|---|
| `input.missing` | `required input has no attachment binding` (M) |
| `input.invalid` | `content does not match the pinned deliverable schema` (M; names no field) |
| `input.unknown` | `binding is not declared by the selected workflow version` |

### `queue_wait` (only on a queued task; the first that applies)

| value | meaning |
|---|---|
| `running` | the task already has a pending, active or cancelling run |
| `container` | legacy non-runnable parent |
| `cancelled_child` | a child task was cancelled |
| `children` | children are still open |
| `project` | the task has no project |
| `project_access_revoked` | the person who queued it is not a project member (self-hosted) |
| `repository` | the repository selection does not resolve (typically no `repo` in a project with several) |
| `workflow_deleting` | the workflow is being deleted |
| `configuration` | `launch_problem` is set |
| `project_full` | the project's run cap is reached (self-hosted) |

`null` with a `queue_position` means it waits its turn. Not shown by `queue_wait`: queue draining switched
off for the account, no free seat, every candidate runner at its usage limit.

## 4. Run level

### `status`

`pending` (waiting for a runner), `active` (accepted; a parked run is still `active`), `cancelling`,
`completed`, `halted`, `cancelled`. `declined` exists in the schema but is no longer produced: a permanently
declined run is deleted.

### `pending_reason` (only while `pending`; `null` before the first placement attempt)

| code | fields | meaning |
|---|---|---|
| `runner_offline` | `runner_key_id, runner_name` | the task is pinned to a key whose runner is not connected |
| `runner_invalid` | `runner_key_id, runner_name, reasons[]` | the pinned runner reports a problem; `reasons[].kind` is `harness_not_reported`, `harness_error`, `runner_too_old` or `no_harness_enabled`, with a `text` |
| `runner_unsuitable` | `runner_key_id, runner_name, harness, model?` | the pinned runner lacks the harness or model |
| `runner_busy` | `runner_key_id, runner_name, running, max` | the pinned runner is at its parallel-run cap (M) |
| `runner_limit_reached` | `runner_key_id, runner_name, harness, resets_at` | the pinned runner is over a provider usage limit |
| `no_matching_runner` | `harness, model?` | no online runner suits the run; also what you see when every runner is offline |
| `all_matching_limit_reached` | `harness, resets_at` | every suitable runner is over its usage limit |
| `all_matching_busy` | `runners` | every suitable runner is at its cap |
| `account_full` | `used, seat_count` | all seats are in use; `{0, 0}` means no seats, for example no valid self-hosted license |
| `project_full` | `used, max_concurrent_runs` | the project's run cap (self-hosted) |
| `project_access_revoked` | | the run's creator is no longer a project member, or the project is gone |
| `awaiting_source_runner` | `runner_id` | a resumed run waits for the runner that holds the original |

A partner's harness and model count like the node's own: a reason that names a `harness` or a `model`
may name a partner's, and no field says which node or mode it belongs to. Compare it with the run's
`exec_profile`, where each agent node lists its partners' runtimes under `pair`.

### `halt_kind` (with `status: halted`)

| kind | `outcome.reason` | meaning |
|---|---|---|
| `runner` | the runner's text, for example `plan-directed halt` (M) | the runner stopped the run: a `cancel` node was reached (that is what "plan-directed halt" means, with `failed_node` the cancel node), a node failed, or, from Shepherd 9.0.0 on, a repository or profile could not be prepared (`<code>: <message>`, section 5, with `failed_node` the first node) |
| `limit` | the runner's text | a provider usage limit; `limit_wait` says which and when it resets. The server starts a new run by itself (below) |
| `lease_expired` | none | the runner stopped reporting (crashed, lost its connection) for longer than the lease |
| `undelivered` | `no runner confirmed the start after <n> attempts` | the run was offered several times (three by default) and never accepted |
| `no_project` | `task has no project` | |
| `project_missing` | `project <id> for this run was not found` | |
| `no_repo` | `task has no repo binding` | the repository selection stopped resolving before dispatch |
| `input_snapshot_missing` | `run predates validated input snapshots; create a new run` | |
| `resume.execution-unpinned` | `this agent run predates execution snapshots; start a new run instead of resuming it` | |

Kinds written for workflow deletion (`cancel_lease_expired`, `fleet_quiescence`, `deletion_unclaimed`,
`deletion_administrative`) come with `status: cancelled`.

A `limit` halt is readmitted automatically, about a minute after `limit_wait.resets_at`, when the halt is
less than 8 days old, the source runner is connected and not limited, no later run of the task exists and
(self-hosted) the creator is still a project member. The new run carries `source_run_id` of the halted one.
A `limit` halt without `resets_at` is never readmitted automatically.

### Run refusals

| call | status | message |
|---|---|---|
| `start_run` | 409 | `task.launch_problem` "the task cannot be launched as it is configured", with `problem` (M) |
| `start_run` | 409 | "task has no repo binding" (M) |
| `start_run` | 422 | "task inputs are not ready", with the readiness object in `details` (M) |
| `start_run` | 409 | "task already has a run in progress" |
| `start_run` | 409 | `task.container` "task <id> is a container and never runs" |
| `start_run` | 409 | `task.not_ready` "task <id> has <n> open children" |
| `get_run`, `get_run_events` | 404 | "run with id <id> not found" (M: the run was declined and removed, or never existed) |
| `answer_wait` | 409 | "run(<id>) is not awaiting an answer at node(<node>)" |
| `answer_wait` | 409 | "node(<node>) of run(<id>) is awaiting an answer at iteration <i>, attempt <a>, round <r> — not at iteration <i>, attempt <a>, round <r>" |
| `answer_wait` | 409 | "run(<id>) has no runner" |
| cancel (`PATCH /runs/{id}`) | 409 | "run <id> is not cancellable in status <status>" |
| resume (`POST /runs/{id}/resume`) | 409 | "run <id> is <status>, and only a halted run can be resumed", or a `readmission_unavailable` text such as "run <id> names no runner, so there is no worktree to resume from" |

## 5. Runner codes

### Declines: the runner refuses a run before any node starts

A permanent decline deletes the run; a transient one sends it back to `pending` and the server offers it
again at once. The reason text is not readable through the tools once the run is deleted; it appears in the
runner's log as `shepherd: run <id> declined — <code>: <message>`.

From Shepherd 9.0.0 on, a run starts before its repositories are prepared. A code marked **halt** below then
stands at the head of a halt's reason, `<code>: <message>`, before the run enters a node: the run stays and
can be resumed (`run-time.md`, section 8). **Halt only** codes never decline a run.

| code | kind | message (template) or meaning |
|---|---|---|
| `bundle.invalid` | permanent | the workflow does not compile: `<stage>: <n> diagnostic(s): <code> [<document> <where>] <message>; ...` (at most five, then `; and <n> more`) |
| `script.syntax` | permanent; for the shell text of a profile, from 9.0.0 on: halt | `<where>: the script does not parse: <error>` |
| `profile.unbound` | permanent; from 9.0.0 on: halt | `<n> profile(s) the plan names are not defined at the run's start commit: ...` |
| `profile.command-missing` | permanent; from 9.0.0 on: halt | a profile's command or script is not on the runner's PATH or does not exist |
| `workspace.unbound` | permanent; from 9.0.0 on: halt, except for an address that cannot work | an address that cannot work, for example `the server lists no URL for project '<p>' repo '<r>', and this runner has no binding for it: add [projects.<p>.repos.<r>] to the runner config to bind a checkout of your own`; or a repository or base branch that does not exist or that this machine may not read |
| `workspace.fetch` | transient; from 9.0.0 on: halt, after the runner's own retries | cloning or fetching a repository failed for a reason that may pass, such as the network; a clone that cannot succeed (no such repository, no access) is `workspace.unbound` instead, naming the URL and the binding to add |
| `workspace.lfs-unavailable` | permanent; from 9.0.0 on: halt | the repository uses Git LFS and git-lfs is missing or unconfigured on the runner |
| `workspace.submodule-relative-url` | permanent; from 9.0.0 on: halt | a relative submodule URL and no `origin` remote |
| `workspace.invalid` | halt only, from 9.0.0 on | anything else git or the runner's disk reports, such as a full disk or a lock file that stays |
| `workspace.interrupted` | halt only, from 9.0.0 on | `the process that prepared the run's repositories ended; resume the run to prepare again`; no repository is at fault |
| `workspace.branch-moved` | halt only, from 9.0.0 on | a resumed run whose working copy was removed, and whose branch in the runner's clone has moved since or is in use there; the message says what to put back and the node to resume at |
| `input.invalid` | permanent | `$input '<name>' does not match its schema: <n> error(s): ...` or `missing $input payload for '<name>': ...` |
| `exec-profile.invalid` | permanent | `execution profile must identify agent node '<name>' (<id>) exactly once`; for a partner, `execution profile entry for agent node '<name>' (<id>) gives no runtime for its declared '<mode>' partner` |
| `dispatch.unresolvable` | permanent | `<node> cannot be dispatched: <cause>`, for example `harness '<h>' requires a [<section>] runner configuration`, or for a partner `the '<mode>' partner runs on harness '<h>'; a partner runs on: claude-code, codex` |
| `bundle.download` | transient | fetching the workflow failed |
| `bundle.hash-mismatch` | permanent | a fetched document does not match its hash |
| `capacity.busy` | transient | `All <n> executor processes are still occupied; retry this run.` |
| `resume.busy`, `accept.timeout` | transient | |
| `accept.retries-exhausted` | permanent | `declined transiently <n> times in a row by this runner; the latest refusal was <code>: <message>` (after three transient declines; M in a server log) |
| `runner.internal` | permanent; while the repositories are prepared, from 9.0.0 on: halt | `the runner failed to execute this run (<type>): <error>`; in a halt `<type>: <error>` |
| `resume.*` | permanent | readmissions only, for example `resume.plan-halted` `the run halted itself; pick a node to restart from` |

With several permanent problems the message is `<code>: <message>; <code>: <message>`, cut at 2000
characters; the first code is the decline's code. A halt for several repositories reads
`<code>: <n> of <m> repositories could not be prepared: <repository>: <message>; <repository>: <code>: <message>`,
then `; and <k> more`.

The two partner declines should not happen: the server sends a runtime for every declared partner, and
it refuses a partner off `claude-code` and `codex` when the version is published, when a task is
launched and when an override is written. A run that meets one was sent by a server older than partners
(after a rollback, say) or outside those checks: tell the server's operator, and put the partner's
runtime, or the task's partner override, on `claude-code` or `codex`. `shepherd preflight` prints the
same two problems.

Three more causes of `dispatch.unresolvable` come from a node's `guard` or `watch` partner, when the run
puts the node's executor where that partner cannot sit:

- `its '<mode>' partner runs here only on an executor running on claude-code or codex, and the execution
  snapshot puts the executor on harness '<h>'`, for a `guard` or a `watch`;
- on a Windows runner, for a guarded node whose executor runs on `codex`: `its 'guard' partner cannot run
  on an executor running on codex on win32`;
- on a Windows runner, for a watched node whose executor runs on `codex`: `its 'watch' partner cannot run
  on an executor running on codex on win32: the watcher's Codex client is not built for win32`.

The server checks a task's node override only when it is written (section 3), so an override written
before the node had its partner can cause the first. Fix: remove or change the task's override for that
node in `exec_overrides`. For the other two, run the task on a runner that is not on Windows (pin it
with `runner_key_id`), put the node's executor on `claude-code`, or remove the guard or the watch in a
new version.

A runner whose operator turned on the runner's own guard (`[guard] policy_file` in its configuration)
guards every agent node, and declines a run with an agent node it cannot guard, with the cause `this
runner guards every agent node, and its guard runs only on an executor running on claude-code or codex;
the execution snapshot puts the executor on harness '<h>'` for a node on `cursor-cli` or `opencode`, or
`this runner guards every agent node, and its guard cannot run on an executor running on codex on
win32` on a Windows runner. That check comes before the workflow guard's own. The server's placement does
not know about that guard and keeps sending the runner such runs, each declined and deleted. Fix: the
task runs on another runner, or its node on a harness that guard sits on (`claude-code`, or `codex` off
Windows); the runner's operator can turn that guard off, or remove those harnesses from the key's
`enabled_harnesses` so that such runs stop being placed there.

The server does not know these declines either: the run is deleted, the task goes back to `pending`,
nothing retries it, and placed again it can land on the same runner. `shepherd preflight` on the runner
machine prints each of them.

### Compile diagnostics (inside `bundle.invalid`, and printed by `shepherd validate`)

The runner's compiler repeats most server rules under its own codes (`parse.*`, `link.*`, `validate.*`,
`rework.*`). The ones the server does not apply are in `runner-only-rules.md`. `shepherd validate` adds
`publish.*` (the server's publish rules, as a local preview) and `script.*` (`script.syntax`,
`script.unconsumed-input`, `script.undeclared-output`); those never decline a run, except `script.syntax`.

The runner's compiler refuses a `guard` or a `watch` on an executor on `cursor-cli` or `opencode`
(`validate.pair-mode-unsupported` at `nodes.<node>.pair.<mode>`), which the server refuses first as
`pair.harness-unsupported`; it runs both beside `claude-code` and `codex`.

For `validate.pair-mode-conflict` at `nodes.<node>.pair.interview` choose one of `advise` and
`interview`. For `validate.pair-transcript-unusable` at `nodes.<node>.pair.interview.transcript`
check `produces` and the pinned definition. Use Markdown without `sections`, a required `int`
field `rounds` and a required `string` field `outcome` with `enum: [answered, needs_owner]`.
Remove all other fields. Pin the corrected version in the workflow.

The runner also checks `validate.pair-verdict-unusable` at
`nodes.<node>.pair.review.verdict`, ``the runner writes the review loop's verdict into deliverable
'<d>': the node must produce it, and it must be a JSON deliverable whose fields are exactly these (its
name and id are yours): fields: {...}``. The server checks only that the node produces the
verdict deliverable, so a version whose verdict deliverable declares other fields publishes and every
run of it is declined `bundle.invalid` with this code. Fix: a new version of that deliverable with
exactly the fields the message prints (the authoring skill's `references/dialect.md`, "Partners", has
them as a block), and a new workflow version that pins it.

### Node failures (halt reason `node '<name>' failed: <code>: <message>`)

| code | message (template) |
|---|---|
| `interview.skipped` | the executor finished without an answered batch |
| `interview.batch_invalid` | unreadable or invalid question file, e.g. a duplicate ID or a batch over 64 KiB |
| `interview.ambiguous_request` | a batch alongside `questions.json`, or an error checking whether that file exists |
| `interview.over_budget` | a batch beyond `max_rounds` |
| `interview.late_batch` | a turn that cannot ask wrote a batch, or the runner could not establish whether it did |
| `interview.answers_invalid` | malformed or oversized reply, or answers do not cover the question IDs exactly once |
| `interview.transcript_oversize` | the full record exceeds the 10 MiB Markdown body limit |
| `node.exhausted` | the last attempt's message; the underlying code is `detail.last.code` |
| `carrier.missing_output` | `declared output '<d>' has no <d>.json in out/`; `markdown output '<d>' has no <d>.md body` |
| `carrier.invalid_payload` | `output '<d>' does not match its schema: <n> error(s): <d>.<field>: ...`; `output '<d>' lacks section '<heading>' (outline position <n>)`; `output '<d>' (<d>.json) is not parseable`; `output '<d>' is not an object`; `html output '<d>' has fields; its <d>.json must be {}` |
| `carrier.oversize_signal` | `deliverable '<d>' is <n> bytes serialized (> <limit>...); ...` |
| `agent.sentinel_missing` | `no SHEPHERD_STATUS: line in the ... result tail or full result after <n> continuation turn(s)` |
| `agent.session_failed` | `<harness> failed (<subtype>) before emitting SHEPHERD_STATUS:` |
| `agent.unexpected_escalation` | `` the agent wrote questions.json but node '<node>' declares no escalation block; add `escalation:` to let it ask `` or `the runner could not tell whether the agent wrote questions.json on node '<node>', which declares no escalation block (<error>)` |
| `agent.malformed_escalation` | `the escalation carrier questions.json <problem>` |
| `agent.escalation_exhausted` | `the agent asked in round <n> but node '<node>' declares max_rounds: <m>` |
| `agent.escalation_timeout` | `no escalation answer on topic '<topic>' within <n>s` |
| `claude.no_envelope` | `claude produced no result envelope (exit code <n>)` |
| `codex.failed` | `codex session failed (exit code <n>): <text>` |
| `codex.quota` | `codex account has no quota left: <text>` |
| `command.not_found` | `executable not found: '<argv0>'` |
| `profile.missing` / `profile.unknown` | `.shepherd/profiles.yml not found in the checked-out tree` / `profile '<name>' is not defined in .shepherd/profiles.yml; has: <names>` |
| `signal.timeout` | `no signal on topic '<topic>' within <n>s` (a gate's `timeout_s`) |
| `map.over-limit` / `map.member_failed` | `map '<id>' sized <n> members over its limit <m> ...` / `map members failed: <ids>` |
| `node.park_exhausted` / `node.park_churn` | parked past the 48-hour budget / re-parked too often |
| `guard.breaker` | `<guards> denied <n> action(s) in this attempt, the last <k> in a row, so the turn was stopped; the last denied action was <tool> <command or path>: <reason>`, where `<guards>` is `the workflow's guard`, `the runner's guard` or, when both are armed, `the runner's and the workflow's guards`; when some calls got no decision, `<guards> denied <n> action(s) in this attempt, <u> of them with no decision, the last <k> in a row, ...` |
| `guard.unwitnessed` | on a Claude Code executor: `the executor's call <id> (<tool> <command or path>) ran with no decision from <guards>: the guard's hook did not fire (a managed policy or a broken hook can switch it off)`, or `... ran although <guard> denied it`; on a Codex executor: `the executor's call <item> (<tool> <command or path>) ran with no allow from <guards> recorded before it, and has already run: codex lets a call run when the guard's hook is skipped, fails or times out`, `... ran with no allow from <guards>: the model's web search is the provider's hosted tool, which no hook sees, and the search has already run`, ``the executor's call <id> (Bash <command>) ran in <directory>, while <guards> judged it in the working directory <cwd>: codex runs a shell command in the `workdir` its model passes, which the guard's hook is never shown, and the call has already run``, or `... ran, and codex recorded no directory for it in its rollout, so the runner cannot tell whether it ran in the working directory <cwd>, where <guards> judged it` |
| `guard.tmpdir_refused` | `the executor's private temporary directory <path> <what is wrong with it>, so this guarded attempt cannot run`; retried like a failed session |
| `agent.runtime_unsupported` | `<harness> requires an explicit model and supports neither effort nor extra_args`, for a `cursor-cli` or `opencode` node that names no model, or names an effort or extra arguments; also a run that a runner with its own guard took up again after the guard was turned on, when its next node is on a harness that guard cannot sit on: `this runner guards every agent node, and its guard ...`, the sentence of the decline (section 5); the node fails at once, before any agent starts. A node on such a harness that was in the middle of an attempt replays its recorded turns and fails with the same code and sentence at its first executor turn that runs live, with no executor started (an adviser's or a reviewer's step that comes first still runs, and a review loop that ends with no live executor turn completes the node) |
| `node.internal_error` | an unexpected error inside the runner |

Outside this pattern: `plan-directed halt` (a `cancel` node was reached, M),
`switch '<node>': value '<v>' of '<field>' has no route and no default`, and the halts before the first node
(`<code>: <message>`, "Declines" above).

**A partner's failures.** An adviser, respondent or reviewer runs as a session of its own harness and fails with
that harness's codes (`claude.*`, `codex.*`), under the rule an executor's session follows: what parks an
executor parks the node (below); what can never succeed (a missing CLI, say) fails it at once, with no
further attempt; anything else spends one of the node's attempts, and the next attempt
starts over, executor and partners alike. An adviser session its harness reports failed is
`agent.session_failed` `the advise partner's session failed (<subtype>) before it replied`. In the
failure's `detail`, `session_id` is the executor's session and `partner_session_id` the partner's. A
reviewer that runs but returns no valid verdict, even when asked once more, is not a failure: the review
loop ends `partner_unavailable` and the node completes. The same goes for running out of review rounds:
it ends `round_cap` or `needs_person`, never a node failure.

**A guard's denies and failures.** A decision that misses the runner's deadline, a guard session that
fails, a launch that fails in a way a retry may cure, and an answer that is not the decision object are
each a deny, whose reason says which: `the guard gave no decision within <n>s`, `the guard's session
failed (<subtype>, exit code <n>)`, `the guard could not decide: <code>: <message>`, `the guard's answer
was not the JSON object the runner asked for: <text>`, `the guard's hook gave no answer, so the CLI
blocked the call`, and, from the runner itself, `the runner could not ask the guard: <type>: <error>` or
`the runner could not record the guard's decision: <error>`. A denied call alone never fails the node:
denies fail it through `guard.breaker`, after three in a row or ten in one attempt, at once and with no
further attempt; its `detail` holds `denied`, `undecided` (the denies that were no decision of the
guard's), `in_a_row`, `tool`, `action` and `reason`. Read the node's `deny` notes (`run-time.md`, "A
node with partners"):

- denies whose reasons are the guard's own judgement: the executor kept trying what the policy forbids,
  so state the policy in the executor's prompt or the task, or change the policy if it forbids ordinary
  work;
- denies whose reasons the runner wrote (a deadline, a failed session, an answer that was not the
  object): put the guard on a model that answers within the deadline, or fix its harness on the runner.
  The deadline (`[guard] decision_timeout_s` in the runner's configuration, 30 s by default) also counts
  the wait for a free partner slot on a busy runner: its operator raises `partner_max_concurrent` with
  `claude_max_concurrent` and `codex_max_concurrent`.

A failure of the guard's own launch follows the kind of its error, as an agent session of its harness
does; only an error a retry may cure (`claude.no_envelope`, `codex.failed` and the like) is the
counted deny `the guard could not decide: <code>: <message>` above. An error that parks a
session parks the node with that code (`claude.budget`, `claude.login_required`, `claude.offline`,
`codex.budget`, `codex.login_required`, `codex.offline`, `codex.rate_limited`; below); when the node
resumes, the executor's session goes on and the call is decided when the executor makes it again. An
error that can never succeed fails the node at once, with no further attempt, with that code (a missing
CLI, `claude.not_found` or `codex.not_found`; credentials the runner cannot obtain, `claude.credentials`
or `codex.credentials`; a request the provider refuses, `codex.bad_request`), the message opening with
`<guard> could not decide the executor's call (<tool> <command or path>):`, where `<guard>` is `the
workflow's guard` or `the runner's guard`: fix the guard's harness on the runner, or, for
`codex.bad_request`, the guard's model or effort (its `runtime` in the workflow or the task's partner
override, or `[guard]` for the runner's own guard). Neither a park nor such a failure sends a `deny`
note or counts toward the breaker.

`guard.unwitnessed` on a Claude Code executor (`detail`: `tool_use_id`, `tool`) means Claude Code on the
runner machine ran a call without asking the guard, or ran one the guard denied: a managed Claude Code
policy or a broken hook switched the hook off. Only the runner's operator can fix that machine's Claude
Code configuration; until then run the task on another runner, or publish a version without the guard.

On a Codex executor the guard detects and stops: codex lets a call run when the guard's hook never
answers, and runs a shell command in a `workdir` its model passes, which the hook is never shown; the
runner finds such a call in the executor's stream, or in codex's record of where the command ran, after
it ran. Some calls are not found: a sub-agent's call whose hook never answered, which does not reach
the executor's stream; a call that an earlier allow of the same content, which no call used, covers; a
web search or a collaboration call that got past its hook, which is not reliably found; and a command
still running when the turn ends, which is not checked for where it ran. `guard.unwitnessed`
(`detail`: `item_id` and `tool`, or for a command that ran elsewhere `tool_use_id`, `tool` and
`directory`) then says the call has already run, so check what it did. The first form means a call the
runner cannot match to an allow the guard gave: usually a hook that never started on the runner machine
(a start-up file of the account's shell that prints does not undo a deny). The directory forms mean the
executor, or one of its sub-agents, passed a `workdir` although it was told to write
`cd <dir> && <command>` (the executor in its first turn, a sub-agent through the executor's developer
instructions, which it inherits unless something, such as its role, replaces them for it; say so in
the executor's prompt too), or that codex kept no record of where the command ran (tell the runner's
operator). The
hosted-search form means the executor's Codex model searches the web on the provider's side, where no
hook sees it: run the node on a Codex model whose search goes through codex's own tool, or have the
runner's operator turn Codex's web search off in the runner's codex settings. A call the hook could not
ask the runner about is blocked by codex itself, out of the runner's sight: in codex's block message
(as observed) the executor reads curl's own error and `shepherd: <guards> could not be asked (curl exit
status <n>); the call is denied`, `shepherd: curl not on PATH, so <guards> could not be asked; the call
is denied` when the runner machine has no `curl`, or `shepherd: <guards> gave an answer this client
cannot read; the call is denied`. Such a block has no `deny` note and does not count toward the
breaker, and the blocked call leaves no note of its own; only
the executor's messages may mention it. Calls blocked that way point at the runner machine: tell its
operator (`shepherd doctor` there shows a `curl` warning when `curl` is missing).

With the runner's own guard on, its denies are `deny` notes with `guard: runner`, and the executor reads
`Denied by the runner's guard: <reason>`. A call is asked of the runner's guard first and of the
workflow's only after an allow; each has its own deadline, and the breaker counts both guards' denies
together. A deny the runner's guard wrote about the policy is the operator's policy, which no workflow
can change: ask the runner's operator, or run the task on another runner.

`guard.tmpdir_refused` means the guarded attempt's private temporary directory (`runtime-contract.md` in
the authoring skill, "Partners") was not a directory or was a link (on macOS and Linux also: belonged to
another user, or had a mode other than `0700`), or could not be made; the message names the path and what
is wrong with it. The next attempt uses another
directory. If it repeats, something on the runner machine creates or changes those paths: tell its
operator.

**A watcher's failures.** A watcher never fails the node and has no code of its own. A wake whose
session fails or cannot start leaves no note, the runner logs a warning on its machine, and the work
goes on. Its last look at the end of the turn is the one wake that can stop the node: when that session
meets what parks a session, the node parks (below).

### Park codes (the start of `parked_reason`)

`claude.budget`, `codex.budget` (provider usage limits, with `limit_wait`), `codex.rate_limited`,
`opencode.rate_limited` (short rate limits), `claude.login_required`, `codex.login_required`,
`cursor_cli.login`, `opencode.auth` (the harness on the runner needs a login; retried every 300 s). Other park
codes exist. An adviser's, respondent's or reviewer's session parks the node with the same codes, for its own
harness; when the node resumes, the executor's session continues and the partner runs again. A
watcher's last look at the end of the turn parks the node the same way, with the codes of the watcher's
harness; its wakes during the turn never park it. A guard's launch parks it the same way, with the codes
of the guard's harness, and the call is decided again when the executor makes it (above).
