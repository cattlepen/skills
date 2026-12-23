# The queue and groups

Queueing marks a task for execution. It does not start a run by itself: the server starts queued
tasks automatically only while the account's exhaust queue is on. Iterations are a project's
planning periods; once a project uses them, only the active one feeds the queue.

## Queueing and dequeueing

There is no dedicated queue tool; `queue_task` and `dequeue_task` are API operation ids. Call
them through the generic tools:

```json
{"operation": "POST /tasks/{id}/queue", "request": {"path": {"id": "<task id>"}, "body": {"subtree": false}}}
{"operation": "POST /tasks/{id}/dequeue", "request": {"path": {"id": "<task id>"}, "query": {"subtree": false}}}
```

Both go through `mutate_api_operation` and answer `{"status": 204}`. `subtree: true` takes the
task and every pending task below it, keeping each one's priority and settings. The queue body also takes `priority`, which changes this task's priority only.

Refusals:

| Situation | Reply |
| --- | --- |
| The task has no workflow | 409 `task.launch_problem` "Process not selected", `problem: {code: "process_not_selected"}` |
| Another `launch_problem` | 409 `task.launch_problem` with that problem |
| Required inputs missing or invalid | 422 "task inputs are not ready", with the readiness diagnostics |
| Some task of a subtree cannot be queued | 409 `task.queue_subtree_invalid` "some tasks cannot be queued; no tasks were changed", listing each task and its problem |
| The task is not `pending` | 409 |
| Self-hosted, and you are not an explicit member of the project | 403 "queueing requires explicit project membership" |

A task without a repository choice is accepted into the queue; it then waits (below).

## Reading the queue

`list_tasks{project_id}` shows `queued_at`, `queue_position` and `queue_wait` on each task. The
queue alone, in its own order:

```json
{"operation": "GET /tasks", "request": {"query": {"project_id": "<project id>", "queued": true}}}
```

through `read_api_operation`. A task that is queued and could start has a `queue_position` and
`queue_wait: null`. One that cannot start yet has `queue_position: null` and one `queue_wait`,
the first that applies in this order:

| `queue_wait` | Meaning | What to do |
| --- | --- | --- |
| `running` | A run of this task is already pending or active. | Watch it (`cattlepen-orchestration`). |
| `container` | Legacy non-runnable parent. | Nothing; it closes with its last child. |
| `cancelled_child` | A child task was cancelled. | Decide with the user about that child. |
| `children` | Children are not all `done`. | Wait, or work on the children. |
| `project` | The task has no project. | Move it into one (`PATCH /tasks/{id}` with `project_id`). |
| `project_access_revoked` | The person who queued it is no longer a project member. | Re-grant, or have a member queue it. |
| `repository` | The selection does not resolve: no `repo` in a project of several or no entries, or a named repository the project no longer lists. | `update_task{task_id, repo}` or `readonly_repos`; add an entry to the project. |
| `workflow_deleting` | Its workflow is being deleted. | Ask the user; the deletion decides what happens to the workflow's tasks. |
| `configuration` | `launch_problem` is set. | Fix what it names (see `runners-and-keys.md`). |
| `project_full` | The project's run cap is reached. | Wait, or raise `max_concurrent_runs`. |

`queue_position` is an estimate across the whole account: deepest tasks first (children before
parents), then higher `priority`, then earlier queue time. Measured: two children at depth 1 with
priorities 5 and 3 got positions 1 and 2, a top-level task got 3. Capacity and runner
availability decide what actually starts.

## The exhaust queue (automatic starts)

Read the account setting:

```json
{"operation": "GET /accounts/{id}/settings", "request": {"path": {"id": "<account id>"}}}
```

It returns `{exhaust_queue, queued_ready}`; `queued_ready` counts queued tasks the server would
start now if seats allowed. A plain member cannot read it: measured with role `member`
(`issue_own_key`, `start_run`, `view_account`), it answers 403 `access_denied` "the account grants no
right to this action". Then whether queued tasks start by themselves is unknown: tell the user, and
expect runs to be started by hand. While `exhaust_queue` is `false`, queued tasks wait for someone to
start them (`start_run`), however ready they are. `PATCH /accounts/{id}/settings` with
`{"exhaust_queue": true}` makes the server create runs for ready queued tasks at once, as far as
the account's runner seats allow, and keep doing so as seats free up. Only an account owner (the
`manage_projects` permission) may change it. Turning it on starts runs: ask the user first, and
tell them how many (`queued_ready`).

## Groups and archive

Call `change_task_workspace` with `action: "group"`, a root `task_id`, additional roots in
`task_ids` and a `name`. All roots must belong to the same project. Read the resulting
`workspace.group_id` and `workspace.group_name` on the tasks. Use `rename` with a new name,
`remove` for one root or `ungroup` for all roots. Use `archive` or `restore` on an idle
structure to keep all tasks and run history. The queue operation takes additional
`task_ids` with `subtree: true` and validates all before enqueueing any. Completed dependencies
are reused unless `rerun: true` is explicitly requested on an idle structure.
