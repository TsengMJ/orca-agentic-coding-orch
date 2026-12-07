# GitHub collaboration (1 Issue = 1 draft PR)

Default only. Several issues in one PR is not implemented.

The live control plane is `uv run python -m coding_workflow.server` on health port `8766`. Old `scripts/workflow_server.py` and old Spec entrypoints may remain in the repo, but they are no longer the execution path.

## Shape

- Issue `#N` is the request. Label it `Ready` to enqueue Spec.
- The new control plane claims `Ready` by writing `ongoing` first, then removing `Ready`.
- After the draft PR exists, the Issue keeps only `ongoing`. Workflow status, `Complexity_*`, and `Abort` live on the PR.
- Branch is `feature/<slug>` or `fix/<slug>` (bug label or a `fix:` title selects `fix`). The branch name is decided before Issue labels are wiped and stored in `github.json`.
- The draft PR targets `dev`. Merge is into `dev`, not `master`.
- **Product repo** is `github.repo` / `AAC_GITHUB_REPO` / per-run `github.json.repo`. Issues and PRs open there.
- Spec opens or reuses the draft PR immediately after claim, even before `spec.md` exists. PR body must contain `Refs #<issue>`.
- Before the PR exists, `run_id` is `{repo}-issue-{N}` (repo slash → `-`).
- After publish, `run_id` is `{repo}-pr-{pr}`.
- **Human gate**: keep **exactly one** workflow status label on the PR.
- Low-intervention Spec (`Complexity_BugFix` or `Complexity_SmallEnhancement`) with no open questions and a passing review auto-advances from `Spec_Running` to `Plan_Running`.
- New Feature and higher, or any remaining open questions, stop at `Spec_Done` until a human sets `Spec_Approved`.
- `Spec_Done` / `Spec_Blocked` comments are recorded with `## Spec 回饋已記錄` and do not restart Spec.
- Blocked Spec continues only by replacing `Spec_Blocked` with `Spec_Approved`. The current Spec is then accepted without a rerun.
- `Abort` may be set from `Spec_Running`, `Spec_Done`, or `Spec_Blocked`.
- `plan` is not migrated yet. After the Spec gate opens, the new dispatcher fails closed and the PR stays at `Plan_Running` or `Spec_Approved`. It does not call old Plan scripts.

## Spec labels

Issue:

| Label | Meaning |
| --- | --- |
| `Ready` | Ready to start |
| `ongoing` | Claimed by the new control plane |

PR workflow status, exactly one at a time:

| Label | Meaning |
| --- | --- |
| `Spec_Running` | Spec in progress |
| `Spec_Done` | Spec finished; wait for `Spec_Approved` |
| `Spec_Approved` | Human accepted the current Spec |
| `Spec_Blocked` | Spec failed, 3 reviews failed, or progress conflict |
| `Plan_Running` | Low-intervention auto-advance wrote the next-stage running signal |
| `Abort` | Stopped |

Complexity, exactly one after classify, durable and not stripped by exclusive replace:

| Grade | Label |
| --- | --- |
| Bug Fix | `Complexity_BugFix` |
| Small Enhancement | `Complexity_SmallEnhancement` |
| New Feature | `Complexity_NewFeature` |
| Architecture / Data Flow Change | `Complexity_Architecture` |
| Security / Critical Change | `Complexity_Security` |

Later-stage labels remain in the catalog so they can be created at startup. Their internal workflows are not migrated in this Spec slice.

## Commands

```bash
# live control plane: issue cron + PR cron + GET /health on 8766
uv run python -m coding_workflow.server
```

Config: `github` and `healer` in [`config/workflow.yaml`](../config/workflow.yaml).
