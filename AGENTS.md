# Agent Guide

This repository holds First Web Scraper, a step-by-step tutorial that teaches
students how to write a web scraper with Python. It is a teaching repository,
not a library. It has no package and no release process.

## Repository Structure

- `docs/`: The Sphinx tutorial, written in Markdown. This is the product.
- `scrapers/crime/scrape.py`: The finished scraper the tutorial builds.
- `tests/`: Runs the tutorial's code samples against a made-up roster page.
- `inmates.csv`: The sample output the scraper writes.
- `pyproject.toml`: Dependencies and tool settings.
- `.github/workflows/docs.yaml`: Builds the docs on every pull request and
  publishes them to Amazon S3 when `main` changes.
- `scripts/`: Helpers for worktrees and the suppression check.

## Teaching content comes first

Students follow the tutorial by typing the code samples and commands shown in
`docs/`. Do not change tutorial text, code samples or the commands it teaches
unless a tool change forces it, and say so in the pull request when you do.
Ruff and ty skip `scrapers/` for the same reason: the script is shown to
students as written, so it is not rewritten to satisfy a linter.

## Setup

```sh
make bootstrap
```

Use these commands while making changes:

```sh
make check   # Fast, non-mutating lint, format, type and workflow checks
make test    # Run the tutorial code samples, offline
make verify  # Full local CI suite: checks, tests and a strict docs build
make docs    # Live-reloading preview, as the README teaches
```

Use `make fix` or `make format` only when you mean to change source files.
`make hooks` may also modify files.

## Tests

`make test` reads every Python sample in `docs/web-scraping.md`, runs it with the
locked `requests` and `bs4` against `tests/fixtures/roster.html` served from
this computer, and checks the printed rows and `inmates.csv`. It never contacts
the county site, so it cannot tell you the real page has changed. Keep the
fixture's names invented. CI runs it, and `ci-ok` requires it.

One sample opens its file with mode `""` and fails. The test expects that
failure; remove the `BROKEN` mark when the lesson is fixed.

## Documentation

Build the docs with `make docs-check`. It fails on warnings. The
`myst.header` warning is silenced in `docs/conf.py` because the tutorial skips
heading levels on purpose. The docs use the `sphinx-palewire-theme` theme.

## Deployment

A push to `main` runs `.github/workflows/docs.yaml`, which uploads the built
site to Amazon S3 under `first-web-scraper`. Never merge or dispatch that
workflow, and never change its secrets, without a person's approval.

## Lint and type suppressions

`make check` includes `make suppression-check`, which compares every `# noqa`
and `# ty: ignore[...]` comment with `scripts/suppression_baseline.json`.
Never add a suppression just to make a check pass. Name the rule and the
reason if one is truly needed.

## Agent skills

Skills live in `.github/skills/<name>/SKILL.md`. Run `make link-skills` (part
of `make bootstrap`) so Claude Code finds them.

## Worktrees and Parallel Agents

Start new work from the remote copy of `main`:

```sh
git fetch origin main
git worktree add -b my-branch ../my-repo-my-branch origin/main
cd ../my-repo-my-branch
make bootstrap
```

- Edit only the current checkout and give each agent its own worktree.
- Do not run `git stash`, `git reset`, `git clean` or `git checkout -- .` in a
  checkout another session may use. Make a temporary commit instead.
- After a pull request merges, remove its worktree and branch.
  `make prune-worktrees` lists what is safe to remove.

## Change Guidelines

- Keep the tutorial text, its code samples and `scrapers/` in step. `make test`
  fails if `scrape.py` differs from the last sample.
- Write Google-style docstrings with `Args`, `Returns` and `Examples` for any
  new Python outside `scrapers/`.
- Never commit `.env` files, `.env.worktree` or credentials.
