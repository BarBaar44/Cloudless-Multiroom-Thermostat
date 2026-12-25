# How this is built

Cloudless Multiroom Thermostat is built by one person supported by an AI coding assistant. This page says plainly who does what, and what keeps the result reliable. Being open about this matters, so the approach is explained below.

## In short

I lead this project, meaning I design, decide, test, and use the integration. [Claude Code](https://claude.com/claude-code) writes the code, and nothing reaches `main` or a release until I have reviewed it, tested it, and merged it myself.

The principle above makes sure I stay in charge of everything that happens within this project. While I do discuss decisions, actions, and follow-ups with Claude, I remain the one driving this project. Given my lack of programming skills, I do depend on Claude to fill this gap. To limit risks here, I have set up a clear quality control check within GitHub to catch the typical AI mistakes. Read all about that below. Claude allows this project to develop fast, but overall quality is very much in our scope.

## Who does what

| | Me (the maintainer) | Claude Code |
|---|---|---|
| What to build, and why | Decides: features, priorities, what goes in which release, what stays out | Proposes options, pushes back, writes up the trade-offs |
| How it behaves | Decides every rule that touches the heating, the hardware or your data | Writes the design down in the issue for me to check |
| Code, tests and docs | Reviews every pull request | Writes them, one small pull request per issue |
| Testing | Runs every change on a test VM with a simulated house, and the heating changes in my own house | Writes the automated tests and makes CI pass |
| Dutch texts | Reviews as a native speaker, decides the terms in the glossary | Writes the first Dutch text next to the English |
| Merging and releases | Merges, tags and publishes every release | Prepares the release pull request (version, changelog) |
| Issues and replies | Writes every reply to you on GitHub and the forum | Never posts on issues or pull requests opened by others |

## How a change gets in

1. **An issue first.** Every change, a fix or a feature, has its own issue that says what and why. Fixes carry the `bug` label.
2. **A small pull request.** One issue, one pull request, linked with `Fixes #N`. The docs page for anything you see or do changes in the same pull request, and so does the Dutch text for every new English one.
3. **Quality gates in CI.** Every pull request must pass them before it can merge:
   - tests on a real Home Assistant core, with at least 97 % coverage in total and more than 95 % in every module, including a closed-loop run against a [simulated house](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/dev/README.md)
   - `ruff` lint and format, strict `mypy` (every function typed), and a complexity limit per function
   - lint, type check, format check and tests for the card
   - Home Assistant's `hassfest` and the Marketplace validation
   - translation checks: no missing keys, placeholders intact, glossary terms respected
   - every week, mutation tests on the core logic and weeks of simulated time
4. **Tested by hand.** I run it on a test VM with the simulated house. Changes to how the heating behaves also run in my own house for a few days.
5. **Merged by me.** I read the diff and the tests, and nothing merges without that.

## Releases

Releases are small and frequent. A feature release holds at most five issues and a patch release holds fixes only, so each one is easy to test and easy to roll back. I tag and publish every release myself; publishing attaches the zip file that HACS downloads (the [Release zip](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/.github/workflows/release-zip.yaml) workflow). The [changelog](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/CHANGELOG.md) says what changed, and the [roadmap](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/ROADMAP.md) says what comes next.

## Where you can see it

- Commits written by Claude Code are authored by `Claude` and carry a `Co-Authored-By: Claude` line. Pull requests it opens say so at the bottom. Merge commits are mine.
- The heating's safety rules are in code and tests, not only in docs: a learning feature can never stop the heating, a lost connection to Home Assistant ends in heating off ([`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml)), and nothing is written to a boiler that is known to harm it.
- Machine translation (DeepL on [Weblate](translating.md)) suggests Dutch texts too. A person reviews them before they merge.

## Why work this way

Programming is a skill I lack. Designing a heating system, knowing my house and testing on real hardware is what I bring. Working this way, the project moves faster than I could alone, and the parts that matter for your house stay in human hands: what it does, how it is tested and when it ships.

Questions or doubts about this? Open an [issue](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues).
