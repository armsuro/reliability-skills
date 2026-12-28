# Reliability Skills

Skills and agents that help your coding assistant write backend code that survives production.

Generated code usually handles the happy path. This package looks for the rest: the payment that
is retried and charged twice, the message lost in a deploy, the migration that locks a busy table,
the one database that everything depends on. It works with Claude Code, Codex and other tools that
read `SKILL.md` skills.

## What you get

| Skill | What it does |
|---|---|
| `write` | Guides the assistant while it writes backend code |
| `review` | Finds reliability bugs in a diff, a folder or a whole project. Changes nothing |
| `report` | Turns a review into an HTML report to share: verdict, fix plan, code excerpts, single points of failure |
| `fix` | Writes a test that simulates the failure, fixes the code, and shows that the test passes |

Two read-only agents support large reviews. `reviewer` traces one service or entry point, and
`verifier` tries to disprove each serious finding before you see it. In Codex, all these names start
with `reliability-`.

There are 78 rules, and they apply to any language:

- **Calls and data:** timeouts, retries, duplicates, transactions, races
- **Work and load:** queues, jobs, schedules, limits, slow queries
- **Failures:** hidden errors, unhandled rejections, shutdown, health checks, monitoring
- **Releases:** API and message changes, and migrations that are only dangerous on large, busy tables
- **Infrastructure:** single points of failure, failover, scaling, backups, expiry
- **Code:** circular imports, unchecked types and outside data

Guides to defaults and common traps cover JavaScript/TypeScript, Python, Go, Java/Kotlin, C#, PHP,
Ruby and Rust, and AWS, Google Cloud, Azure and Kubernetes.

## Install

### Easy way: paste this prompt

Open Claude Code or Codex in your backend project and paste this. It is the same for both.

```
Set up the reliability skills from https://github.com/armsuro/reliability-skills for me.

1. Install them with the commands for the tool you are, and nothing else:
   - Claude Code:
     claude plugin marketplace add armsuro/reliability-skills
     claude plugin install reliability@reliability
   - Codex or another tool:
     git clone --depth 1 https://github.com/armsuro/reliability-skills /tmp/reliability-skills
     sh /tmp/reliability-skills/scripts/install.sh
2. Check that it worked. Claude Code: "claude plugin list" shows reliability. Others: the folder
   ~/.agents/skills/reliability-review exists. If a step fails, show me the error and stop.
3. If this folder is a backend project without .reliability/context.md, create that file. Include
   critical flows, large or busy tables, infrastructure facts, neighboring services and accepted
   risks. Write only what you can see in the code, and mark the rest as "TODO: ask the team". Do not
   open .env or other secret files.
4. Tell me to restart you, and give me the command that reviews my current changes:
   /reliability:review in Claude Code, $reliability-review in Codex.
```

It asks for your approval before it runs the install commands. After the restart, run the review.

### By hand

**Claude Code**

```
claude plugin install reliability --marketplace armsuro/reliability-skills
```

Before version 2.1.275, run `claude plugin marketplace add armsuro/reliability-skills`, and then
`claude plugin install reliability@reliability`.

**Codex, and other tools that read `.agents/skills`**

```
git clone --depth 1 https://github.com/armsuro/reliability-skills
sh reliability-skills/scripts/install.sh                  # for you, in every project
sh reliability-skills/scripts/install.sh --project DIR    # for one project
```

Restart the tool afterwards.

### Update or remove

| | Claude Code | Codex and others |
|---|---|---|
| Update | `claude plugin marketplace update reliability`, then `claude plugin update reliability@reliability` | `git pull` in the clone, then run `install.sh` again |
| Remove | `claude plugin uninstall reliability@reliability` | `install.sh --uninstall` |

## Use

`write` starts by itself when the assistant writes backend code. For the others, ask in
your own words ("is this change safe for production?") or call them by name:

| | Claude Code | Codex |
|---|---|---|
| Review your changes | `/reliability:review` | `$reliability-review` |
| Review a folder | `/reliability:review src/payments` | `$reliability-review src/payments` |
| Review everything | `/reliability:review all` | `$reliability-review all` |
| Map services and single points of failure | `/reliability:review map` | `$reliability-review map` |
| Create an HTML report | `/reliability:report` | `$reliability-report` |
| Fix findings 1 and 3 | `/reliability:fix 1 3` | `$reliability-fix 1 3` |

Add `--json` to a review to use the result in a script.

The HTML report is one file in `.reliability/reports/`. It opens without an internet connection,
works on a phone and prints cleanly. It contains code excerpts, so share it as you would share source
code. It needs Python 3.

## Safe on production projects

- **A review only reads.** It does not edit files, start your application, run tests or migrations,
  connect to databases or clusters, or open files that hold secrets.
- **It runs without permission prompts** in Claude Code's default mode. A small hook,
  [hooks/allow-own-docs.sh](hooks/allow-own-docs.sh), approves reading this plugin's own Markdown
  files and nothing else. The tests fail if a review asks for anything.
- **A fix stays local.** It changes your working copy and runs your tests, so Claude Code asks before
  it runs a command that you have not allowed. To avoid that, allow your test command, for example
  `"Bash(npm test *)"`, in `.claude/settings.json`. It never deploys, pushes, applies
  infrastructure, or migrates a shared database.

These are instructions to an AI assistant, not a sandbox. Keep production credentials out of the
environment where it runs.

## Large systems and teams

**Many services.** For a system with several services, the review first maps who calls whom, with
which timeouts and retries, and what they share. It then looks closely at up to 6 services, the most
critical first, checks the flows between them, and lists what it did not cover. Start with `map`,
then review one service at a time. If your services are in separate repositories, describe the
neighbors in `.reliability/context.md`.

**The same setup for everyone.** Commit this to `.claude/settings.json` in each repository, and
Claude Code offers the plugin to everyone who works there:

```json
{
  "extraKnownMarketplaces": {
    "reliability": { "source": { "source": "github", "repo": "armsuro/reliability-skills" } }
  },
  "enabledPlugins": { "reliability@reliability": true }
}
```

For Codex, run `scripts/install.sh --project DIR` and commit the result.

**Your company's rules.** Keep them in `.reliability/rules/` in each repository, or in one shared
folder that `context.md` names.

## Use it in CI

Review every pull request automatically. On GitHub:

1. Add your Anthropic API key as a repository secret called `ANTHROPIC_API_KEY`.
2. Save this as `.github/workflows/reliability.yml`:

```yaml
name: Reliability review
on: pull_request

permissions:
  contents: read

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - run: npm install -g @anthropic-ai/claude-code
      - run: git clone --depth 1 https://github.com/armsuro/reliability-skills /tmp/reliability-skills
      - run: /tmp/reliability-skills/ci/review.py --base "origin/$BASE" --fail-on never
        env:
          BASE: ${{ github.base_ref }}
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
```

The findings appear on the changed lines and in the summary of the run.

**Block risky merges.** `--fail-on never` only reports. When you trust the results, change it to
`--fail-on critical`. Only confirmed problems that the pull request adds can block it. Older problems
are shown, but never block.

| Option | What it does |
|---|---|
| `--fail-on critical` | Fails on new critical problems. Also `high`, `medium` or `never` |
| `--budget 5` | Stops when the review has cost this many US dollars. The default is 5 |
| `--html report.html` | Also writes the HTML report |
| `--model MODEL` | Uses another Claude model |

**Other CI systems** run the same command. They need Python 3, Claude Code, the API key and the full git
history:

```
ci/review.py --base origin/main --fail-on critical
```

It exits with 0 when the review passes, 1 when a finding blocks, and 2 when the review could not run.

[ci/github-actions.yml](ci/github-actions.yml) is a fuller GitHub example. It skips drafts and forks,
which do not get secrets, cancels outdated runs and saves the HTML report. The CI script needs Claude
Code. It does not work with Codex.

## How a review works

It does not search for missing patterns. For each request, message or job, it lists the side effects
in order and asks what happens if each one is slow, fails, runs twice, or is the last thing the
process does before it dies. The rules then name the problem and give a fix and a way to prove it.
Each finding must have a path from an ordinary event to real harm, and must survive an attempt to
disprove it.

## Adapt it to your project

Both of these are optional, and live in your own repository:

- **`.reliability/context.md`** holds what the code does not show: critical flows, large or busy
  tables, load balancer and queue settings, and accepted risks that should not be reported. Start from the
  [template](skills/review/assets/context-template.md).
- **`.reliability/rules/*.md`** holds your own rules, in the format below.

## Add a rule

Use the next free number of the file's prefix (`TEAM` here is only an example). Add it to a file in [skills/review/references/rules/](skills/review/references/rules/):

```markdown
### TEAM-01 What is wrong, in a few words
- **Severity:** critical, high or medium
- **Find:** what it looks like in code
- **Breaks:** the event, and what then goes wrong for the user or the data
- **Skip when:** when this is fine; this is what prevents false alarms
- **Fix:** the change to make
- **Prove:** a test or fault that shows the bug
```

Then run:

```
scripts/check.py                    # checks rules and links, rebuilds the Codex agents
evals/run.py                        # reviews sample services with known bugs (paid Claude sessions)
```

`evals/cases/` holds small services with planted bugs, code that only looks wrong, and one service
with nothing serious to find. Add a case when you add a rule that is easy to get wrong.

## Release

Raise `version` in [plugin.json](.claude-plugin/plugin.json). Claude Code updates installed copies
only when it changes.

[scripts/package.py](scripts/package.py) builds the edition for Anthropic's plugin directory in
`dist/directory`. It is the same plugin without the hook. Its files are published on the `directory`
branch.

## Limits

It reads code. It cannot see production traffic, and it knows your infrastructure only from the
files in the repository and `.reliability/context.md`. It does not replace load tests, monitoring
or a person's judgment on critical flows.

## License

[MIT](LICENSE)
