# Reliability

Finds, proves and fixes reliability bugs in backend code, such as a payment that is charged twice, a
message lost in a deploy, a migration that locks a busy table, or a single point of failure.

This is the plugin directory edition. The source, the tests and the pull request check are at
[armsuro/reliability-skills](https://github.com/armsuro/reliability-skills). The edition there also has
a small hook that avoids the permission prompts described below:

```
/plugin install reliability --marketplace armsuro/reliability-skills
```

## Use

| Command | What it does |
|---|---|
| `/reliability:review` | Reviews your current changes |
| `/reliability:review src/payments` | Reviews a folder |
| `/reliability:review all` | Reviews the whole project |
| `/reliability:review map` | Maps services and single points of failure |
| `/reliability:report` | Writes an HTML report to `.reliability/reports/`. Needs Python 3 |
| `/reliability:fix 1 3` | Fixes findings 1 and 3, each with a test that simulates the failure |

You can also ask in your own words, for example "is this change safe for production?" The `write`
skill starts by itself while Claude writes backend code.

It has 78 rules that apply to any language, and guides for JavaScript/TypeScript, Python, Go,
Java/Kotlin, C#, PHP, Ruby, Rust, AWS, Google Cloud, Azure and Kubernetes.

## Permission prompts

Claude Code asks before the skills read their own rule files, which are outside your project. To
allow this once and for all, add this to `~/.claude/settings.json`:

```json
{ "permissions": { "allow": ["Read(~/.claude/plugins/**)"] } }
```

`report` and `fix` also ask before they write files or run commands.

## What it touches

- `review` only reads the project. `report` writes two files to `.reliability/reports/`. `fix`
  changes your working copy and runs your tests.
- The skills are told not to open files that hold secrets, connect to databases or cloud accounts,
  deploy, or push. These are instructions to an AI assistant, not a sandbox.
- The plugin has no server and no telemetry, and its script makes no network requests. Claude reads
  your code in the same way as in any other session.
- An HTML report contains excerpts of your code. Share it as you would share source code.

## Adapt it

Describe critical flows, large tables and accepted risks in `.reliability/context.md`, and put your
own rules in `.reliability/rules/`. The review reads both.

## Limits

It reads code and does not run your system. It does not replace load tests, monitoring or a person's
judgment on critical flows.

## License

MIT. See the LICENSE file.
