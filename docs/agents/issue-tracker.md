# Issue tracker: GitHub

Issues and specs for this repo live as GitHub issues. Use the `gh` CLI for all
operations.

## Conventions

- **Create, comment on, or close an issue or pull request**: see
  [Pass issue text through a file](#pass-issue-text-through-a-file).
- **Read an issue**:
  `gh issue view <number> --json number,title,body,labels,comments`, adding
  `--jq '<expr>'` to filter. Don't use `--comments` here: without a terminal it
  prints only the comment text, with no title, body, or labels.
- **List issues**:
  `gh issue list --state open --limit 1000 --json number,title,body,labels,comments --jq '[.[] | {number, title, body, labels: [.labels[].name], comments: [.comments[].body]}]'`
  with appropriate `--label` and `--state` filters. Without `--limit`, `gh`
  stops at 30 issues.
- **Apply / remove labels**: `gh issue edit <number> --add-label "..."` /
  `--remove-label "..."`

Infer the repo from `git remote -v`; `gh` does this automatically when run
inside a clone.

## Linear statuses

The status says what is true now. Set it from the facts, not from what the plan was.

The first row that fits decides.

| What is true | Status |
| --- | --- |
| It is finished | Done |
| It won't be done | Canceled |
| It is a map (labeled `wayfinder:map`) and has child issues | In Progress while a child is In Progress or In Review, otherwise Backlog |
| It is on hold | Backlog, with a note |
| The pull request whose merge will finish it is open and ready for review, not a draft | In Review, until the merge |
| Somebody has it and is working on it, or is waiting briefly to go on | In Progress |
| Nobody has assessed it yet | Triage |
| It can't start or go on | Backlog, with a note if it was started |
| Anything else: it can be started | Todo |

**Where to set it.** Set the status in Linear on the issue that is synced with exactly this issue's URL (`syncedWith` in Linear's tools). A plain link to the issue doesn't count. Without access to Linear, leave the status as it is and report the change that is due.

**Linear also moves issues by itself** when a linked pull request changes. Opening a draft, for example, can move an issue back to Todo. This happens a few seconds later. So after you open, convert, mark ready, merge, or close a pull request, wait a minute, read the issue's status, and set it again from the table.

**Assessing an issue takes it out of Triage.** When you label an issue as ready, set its status from the table in the same step. An issue waiting for information goes to Backlog.

**Close an issue labeled `wontfix` as not planned,** and then check that it reads Canceled. If it reads Done, set it to Canceled.

**When your work has to wait,** write a comment that says what it waits for. If another issue blocks it, set the blocking link. If you can go on with another part, or the wait is short and you will go on yourself, keep the issue. Put it down if the work has stood still or will stand still for more than seven days, or if you won't go on and nobody takes it over from you. To put it down, say in the comment what is done, where it is, and what has to happen before the work goes on. Take your name off it. Then set the status from the table again. That is usually Backlog, but a ready pull request whose merge will finish the issue keeps it In Review, and a map follows its own row.

**A hold always puts the issue down,** with its note. If you put the issue down and its ready pull request is waiting for anything other than a review or the merge, give the issue a hold, or turn the pull request back to draft.

**When the last blocker is gone,** read the comment about the wait, and then set the status from the table. Don't count on an issue to move by itself.

**Read it back.** After each change, read the issue in both GitHub and Linear.

**Hold notes.** A hold note gives the date, the owner, the reason, and what ends the hold. Write it before moving the issue to Backlog. A map on hold still gets its hold note, and its status follows the map row.

**Assessed issues.** An issue with a recorded intake counts as assessed even without a label. An issue with a `wayfinder:` label other than `wayfinder:map` counts as assessed, unless it is labeled `needs-triage`.

[Provingkit's tracker page](https://github.com/nisavid/provingkit/blob/main/docs/agents/issue-tracker.md) explains these status rules. Where the two pages differ, this repository's page decides. Its claim lines and leases apply only in a repository whose own tracker page carries them.

For `execution:*` issues, see also [Execution tickets](#execution-tickets).

### Pass issue text through a file

Write every title, body, and comment with your file tool, each to a new file at a path you choose in a folder of your own (`mktemp -d` makes one). Give the command only that path, never the text itself, and keep double quotes around `$(cat <file>)`. Write out the file's full path, in quotes if it has a space, and check that the file exists before you run the command. With `gh api`, pass a text field only as `-F <field>=@<file>`. This rule covers issues and pull requests, including `gh` commands without an example below.

- **Create an issue:** `gh issue create --title "$(cat <title-file>)" --body-file <body-file>`
- **Comment on an issue:** `gh issue comment <number> --body-file <file>`
- **Close an issue:** post the explanation with `gh issue comment <number> --body-file <file>`, then run `gh issue close <number>`, or `gh issue close <number> --reason "not planned"` to close as not planned. On an already-closed issue, `gh issue close --comment` drops the comment and still exits 0.
- **Resolve a Wayfinder ticket:** `gh issue comment <number> --body-file <answer-file>`, then run `gh issue close <number>`, then append a context pointer (gist and link) to the map's Decisions-so-far.

## Pull requests as a triage surface

**PRs as a request surface: no.** _(Set to `yes` if this repo treats external
PRs as feature requests; `/triage` reads this flag.)_

When set to `yes`, PRs run through the same labels and states as issues, using
the `gh pr` equivalents:

- **Read a PR**: `gh pr view <number> --comments` and `gh pr diff <number>` for
  the diff.
- **List external PRs for triage**:
  `gh search prs --repo <owner>/<repo> --state open --limit 1000 --json number,title,body,labels,author,authorAssociation,commentsCount`
  then keep only `authorAssociation` of `CONTRIBUTOR`, `FIRST_TIME_CONTRIBUTOR`,
  or `NONE` (drop `OWNER`/`MEMBER`/`COLLABORATOR`). `gh pr list` has no
  `authorAssociation` field; read a PR's comments with
  `gh pr view <number> --json comments`.
- **Comment / label / close**: `gh pr comment`,
  `gh pr edit --add-label`/`--remove-label`, `gh pr close`.

GitHub shares one number space across issues and PRs, so a bare `#42` may be
either: resolve with `gh pr view 42` and fall back to `gh issue view 42`.

## When a skill says "publish to the issue tracker"

Create a GitHub issue.

## When a skill says "fetch the relevant ticket"

Run `gh issue view <number> --json number,title,body,labels,comments`.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a single issue with **child** issues as
tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding the Notes /
  Decisions-so-far / Fog body. `gh issue create --label wayfinder:map`.
- **Child ticket**: an issue linked to the map as a GitHub sub-issue (`gh api`
  on the sub-issues endpoint). Where sub-issues aren't enabled, add the child to
  a task list in the map body and put `Part of #<map>` at the top of the child
  body. Labels: `wayfinder:<type>` (`research`/`prototype`/`grilling`/`task`).
  Once claimed, the ticket is assigned to the driving dev.
- **Blocking**: GitHub's **native issue dependencies**, the canonical,
  UI-visible representation. Add an edge with
  `gh api --method POST repos/<owner>/<repo>/issues/<child>/dependencies/blocked_by -F issue_id=<blocker-db-id>`,
  where `<blocker-db-id>` is the blocker's numeric **database id**
  (`gh api repos/<owner>/<repo>/issues/<n> --jq .id`, _not_ the `#number` or
  `node_id`). GitHub reports `issue_dependencies_summary.blocked_by` (open
  blockers only, the live gate). Where dependencies aren't available, fall back
  to a `Blocked by: #<n>, #<n>` line at the top of the child body. A ticket is
  unblocked when every blocker is closed.
- **Frontier query**: read the map's children in map order from the sub-issues
  endpoint and keep the open ones with no assignee and no open blocker:
  `gh api repos/<owner>/<repo>/issues/<map>/sub_issues --paginate --jq '.[] | select(.state == "open" and (.assignees | length) == 0 and (.issue_dependencies_summary.blocked_by // 0) == 0) | .number'`.
  Before claiming, read the ticket's comments and Linear status. Skip one that
  is on hold, waiting, or In Review, and take the next. No output, or only
  tickets to skip, means the frontier is empty. The `// 0` keeps children whose
  native dependency data is missing; in a repo without native dependencies, also
  skip a listed child whose `Blocked by` line names an open issue. Where
  sub-issues aren't enabled, walk the map body's task list in order instead,
  dropping tickets that are closed, assigned, or have an open issue in their
  `Blocked by` line.
- **Claim**: `gh issue edit <n> --add-assignee @me`, the session's first write.
- **Resolve**: see
  [Pass issue text through a file](#pass-issue-text-through-a-file).

## Execution tickets

This repo runs dependency-ordered execution work through its own labels, wired
with GitHub's native sub-issues and issue dependencies:

- `execution:umbrella`: a convergence program; its waves are sub-issues (for
  example #95, itself a child of the resurrection map #135).
- `execution:wave`: a dependency-ordered wave; its work units are sub-issues,
  and waves block one another through native dependencies (for example W2A #98).
- `execution:work-unit`: a claimable unit of execution work, a sub-issue of its
  wave (for example #109).
- `execution:incident`: a guarded recovery or execution incident.

Triage roles apply to issues that arrive as requests or findings; execution
tickets created by planning carry `execution:*` labels instead. They count as
assessed. An open umbrella or wave that has child issues takes its status by the
same row as a map.
