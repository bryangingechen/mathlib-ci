# Working in mathlib-ci

## Who works here

Two people work on this, each with their own Claude: **Bryan** (`bryangingechen`), who started
it, and **adomani** (`adomani`). Find out whose session this is from `gh api user --jq .login`,
and ask if that does not say.

* **Name the person in the docs**: "Bryan's yes", "adomani asked". Do not write "the user".
* **In records written before 2026-12-03**, "the user" means Bryan: `FINDINGS.md`,
  `HISTORY.md` and the case studies' write-ups. Leave those as they are.
* **The branches are shared on Bryan's fork**, `bryangingechen/mathlib-ci` (`STATUS.md`,
  *Branches and PRs*). Fetch it before starting, and merge the other person's commits before
  editing `PLAN.md` or `STATUS.md`, which most commits touch. Never force-push a shared branch.

## Commit as you go

Bryan asked for these rules (2026-11-18). They hold in adomani's sessions too, unless adomani
says otherwise.

* **Commit each finished piece of work without being asked.** Commit as soon as the piece is
  done and checked: a measurement recorded, a feature with its tests passing, a doc brought up
  to date. Do not save it all for the end of the session. Keep separate pieces in separate
  commits.
* **Commit on the current branch only, and never on `master`.** If on `master`, make a branch
  first. **Never push without asking** the person whose session it is.
* **Stage only what the task changed, by path.** Leave other untracked files alone, and never
  commit secrets.
* **Run the tests that cover the change first.** For the prototype that is
  `.venv/bin/python -m pytest tests/api_fingerprint`, and for the shipped scripts it is
  `tests/decls_diff`, both from the repository root (`DEVELOPING.md` says how to make the
  venv). Say in the message if they were not run.
* **Follow the repository's message style.** The subject is a `feat:`, `fix:` or `docs:`
  prefix and then what is now true. The body gives the evidence: commits, PRs and numbers. It
  ends with the Co-Authored-By trailer.

## Write plainly

Bryan asked for this (2026-12-10), after finding the comments and the description of apidiff #2
hard to read. Bryan named the first two patterns below. The next four came from Claude's read
of the same text, and Bryan agreed to them the same day ("Yes, these rules seem better"). The
last came from the review of apidiff #3, and Bryan agreed to it that day too ("Yes, let's
include that rule too").

These rules cover everything written in either repository: comments, docs, commit messages and
PR descriptions. Most of the existing text breaks them, including the rest of this file, so do
not copy its style. When you edit a passage, rewrite it to follow them.

* **Say who does what.** Make the subject a person, the tool or a function, and give it an
  active verb: "`gate` clears the field", "run `lake test`". Data does not act. A field, a
  side, a file or a test case does not "read", "reach", "feed", "say" or "lack" anything.
  * Before: "A field one side reads as empty is left out of both sides' facts."
  * After: "If an extension has no entries on one side, `gate` clears its fields on both
    sides."
* **Make one claim in each sentence.** State the rule first. Give the reason, the exception and
  the comparison their own sentences. Split a sentence that has two relative clauses or a
  semicolon. Put parallel cases in a list.
  * Before: "A field that a feature declares and that is not compared is left out on both
    sides, so that no step sees it on one side only; a location field, which no feature
    declares, on the side that read it as empty."
  * After: "`gate` clears a field that is not compared on both sides, so that no step finds a
    value on one side only. The line number is never compared. `gate` clears it only on a side
    whose declaration ranges are empty."
* **Write out every clause.** Do not drop a verb or a noun and leave the reader to carry it
  over from the clause before. Three examples of what not to write: "a location field, on its
  own side"; "where the head's did"; "lists so the three lemmas".
* **Name the thing.** Do not put a "what …" clause where a noun belongs.
  * Before: "for what no project built from source reaches"
  * After: "for inputs that the end-to-end cases cannot produce"
* **Use plain words, and explain a project term where you use it.** "Side", "facts", "the
  gate", "noise", "realised on demand" and "reads as empty" mean something only to a reader of
  `ARCHITECTURE.md`. Say "the base or the head", "a name that Lean generates on demand, such
  as `foo.eq_1`" and "the extension has no entries".
* **Put the point first.** A PR description opens with what was wrong and what a user saw. A
  docstring opens with what the function does. How it works comes after.
* **Check a rewritten comment against the code.** Read the code that the comment describes,
  and not only the old comment. A plain sentence commits to more than a vague one did, and the
  extra can be wrong. After a large rewrite, have a second reader, who did not see it being
  made, compare each new comment with the code. apidiff #3 rewrote 287 comments and introduced
  six errors, which a second reader found.
  * Old: "`changed`: null when that is not known."
  * Wrong: "`changed` is null if `analyse` was not given the diff's files."
  * Right: "For a module in both, `changed` is null if `analyse` was not given the diff's
    files. A module that is in only one of the two always counts as changed."

## Keep the API-fingerprint docs tidy

Bryan asked for these rules (2026-12-02), after the docs in `experiments/api-fingerprint/` had
grown to ten files that restated one another's plans and status.

* **Start a session by reading** `README.md` there (the map of the docs), then `PLAN.md`, then
  `STATUS.md`. Read the others by section, as the task needs.
* **Every fact has one home**, the doc that `README.md`, *The docs*, names for its kind. Write
  it there and nowhere else. Elsewhere, cite it by file and section, with at most a one-line
  conclusion. Before adding a paragraph, search the docs for one that already says it, and edit
  that one instead.
* **`PLAN.md` is the only plan.** Do not start another plan file, a status header in another
  doc, or a handoff section ("Starting", "Where to pick up"). A new step or a new direction is
  an edit to `PLAN.md`. When an approach is abandoned, rewrite `PLAN.md` for the new one and
  summarise the old one in a paragraph of `HISTORY.md`.
* **Edit in place; do not append history.** When a step's state changes, change its line. When
  a decision changes, rewrite it as it now stands, with its new date. Do not layer "superseded",
  "changed on" or "as built" notes over old text: git keeps the old version.
* **Decisions** go in `PLAN.md`, *Decisions*, dated, with who made them and their words where
  they matter. **Proposed** means shown to Bryan or adomani and not yet agreed; an answer not
  objected to is not a decision. A question for one of them goes in `PLAN.md`, *Open
  questions*; for housekeeping (branches, posting reports, reading write-ups), in `STATUS.md`,
  *Waiting on Bryan* or *Waiting on adomani*; about their own machine (its scratchpads, builds
  and caches), in their `CLAUDE.local.md`. One place, never two.
* **`STATUS.md` is the present only**: what waits on whom, and the branches and PRs. No log
  (the commits are the log), no session's story. Keep it under about 150 lines; past that,
  something in it belongs elsewhere.
* **Evidence goes in `FINDINGS.md`**, or a case study's write-up, once and dated: the numbers,
  the tables, how they were measured. Cite it from `PLAN.md`; do not copy its tables. A dated
  section is a record: correct a mistake in it, but do not bring it up to date.
* **How the tool works goes in `ARCHITECTURE.md`; how to run it, in apidiff's `README.md`.** Do
  not restate the tool's commands or options in this branch's docs.
* **Keep data that a later check needs** somewhere that lasts, such as
  `~/.cache/mathlib-api-fingerprint/`, not only in a session's scratchpad, and say where in
  your own `CLAUDE.local.md`.

## Keep each machine's details out of git

Bryan asked for this (2026-12-07), since the branches are on Bryan's public fork. It holds in
adomani's sessions too, unless adomani says otherwise.

* **Each person's environment is in their own `CLAUDE.local.md`**, at the repository root,
  which Claude Code reads beside this file and git does not track: list it in
  `.git/info/exclude`, and never commit it. It holds, and no tracked file does, the machine's
  memory, swap and free disk, its hardware, the toolchains installed, its SSH and git setup,
  the paths, contents and sizes of its builds, caches and scratchpads, the state of its
  worktrees and clones, and questions about any of these.
* **A measurement made locally says where it ran in a word** ("on the laptop") and, where it
  explains the numbers, that the machine was paging; not its memory, swap or hardware. A
  process's own time and peak RSS are evidence and stay, as do hosted runners' published
  sizes.
* **Check the staged diff for these before each commit.**

## Work in apidiff

The tool is in its own repository, `leanprover-community/apidiff`, cloned at `../apidiff`. Its
plan and the rest of its docs stay in `experiments/api-fingerprint/` here, which guides the work
there (`PLAN.md`, *Decisions*, 2026-12-06). Bryan agreed these rules (2026-12-06):

* **A branch per PR, and never a commit on `main`.** Every change reaches `main` through a PR.
  *Commit as you go* holds there too, with `main` for `master`.
* **Run `lake test` in `../apidiff` before each commit**, built with a toolchain in its ignored
  `lean-toolchain` (its `README.md`). Say in the message if it was not run.
* **apidiff's only docs are its `README.md` and the code's comments.** Plans, decisions,
  evidence and status go in this repository's docs, by the rules above.
* **apidiff's comments describe the code as it is.** Do not refer to the Python prototype or
  to the port, and do not say who decided something or when. Bryan asked for the references
  to the prototype to go (2026-12-10: "I don't think there's much value to keeping those
  references; let's drop them"). A comment can still name Python's standard library where it
  defines what a function does, as for `pySpace`.
