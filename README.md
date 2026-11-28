# Repository Knowledge Agent

A Python agent that discovers GitHub repositories **only when they match a training profile you define**, studies them, and writes a complete MySQL dump to `data/collected_repos.sql`. Everything runs automatically in GitHub Actions: no server, API, secrets or human clicks are needed to collect.

The generated SQL file can be imported once (or again at any time) into any MySQL database through phpMyAdmin. It creates all tables, seeds the categories and profile, and inserts every collected repository, its index row, logs and agent state. Imports are idempotent, so re-importing the file will not duplicate repositories.

## What it does

For each accepted repository it stores:

- name and link
- install steps derived from README commands and dependency manifests
- category (`design`, `coding`, `ai`, `other` or a custom slug)
- a full description built from real README sections and repository metadata
- tags, language, stars, license, `missing_fields`, training version, collection time

It never invents install commands, descriptions or categories. If a field cannot be derived from GitHub data it is stored as `NULL` and listed in `missing_fields`.

## How it runs

```
GitHub (this repository)
┌──────────────────────────────────────┐
│ training.json  (your one-time train) │
│ GitHub Actions:                      │
│  - agent-run.yml (push + hourly)     │
│  - dry-run.yml (manual preview)      │
│ Python agent: discover, collect,     │
│ classify, validate                   │
├──────────────────────────────────────┤
│ docs/          -> GitHub Pages UI    │
│ docs/data.json -> records for UI     │
│ data/*.sql     -> import into MySQL  │
└──────────────────────────────────────┘
```

Each run reads `training.json` and `data/agent_state.json`, searches GitHub using only that profile, skips links already collected, builds and validates records, appends SQL statements to `data/collected_repos.sql`, updates `docs/data.json`, and commits both back to the branch. The only optional secret is `GH_API_TOKEN` for higher GitHub API limits; without it the built-in `github.token` is used.

## Train once

1. Edit `training.json` in this repository: include terms/topics/owners, languages, licenses, minimum stars, freshness, exclusions, description rules, limits and category rules.
2. Commit and push it. **Agent run** starts immediately from the push trigger and then hourly.
3. To preview before collecting, run the **Dry run** workflow. It writes `data/previews/dry_run.json`; it does not change the SQL file.

There is no approval step or pause state. Changing `training.json` is the only training action; you can do it in the file or from the frontend control panel.

## Automatic collection

`agent-run.yml` runs on push of `training.json`, hourly, and on manual `workflow_dispatch`. Each run:

1. Loads the profile and the saved-link/state file, then applies the run interval.
2. Builds GitHub Search queries from the profile only; it never crawls all repositories.
3. Skips known links and exclusion lists before collecting.
4. Re-checks relevance, then fetches metadata, README, dependency files and folder tree.
5. Classifies the repository, builds and validates the record.
6. Appends `INSERT ... ON DUPLICATE KEY UPDATE` statements for the repository, `repo_index`, logs, training profile and agent state to `data/collected_repos.sql`, and adds the record to `docs/data.json`.
7. Respects GitHub rate-limit headers with backoff/retry and continues after a single repository failure.
8. Commits the updated SQL file and frontend data with `contents: write` permission.

## SQL file contents

`data/collected_repos.sql` starts with a schema header and then has append-only statements:

- `rka_categories` with the categories from `training.json` (`other` is always present)
- one `repositories_<slug>` table per category with the standard repository columns
- `repo_index`, `training_profile`, `training_versions`, `agent_state` and `agent_logs`
- repository inserts keyed by unique link, plus `repo_index` rows resolved by link
- log rows and the current profile/state snapshot

The file is committed to git, so its history is also an activity log. To load it into MySQL: create an `utf8mb4` database, open phpMyAdmin, select the database, choose **Import**, upload `data/collected_repos.sql`, and press **Go**. Re-import after any later collection run to refresh the tables.

## GitHub Pages frontend

`docs/` contains a static frontend that reads `docs/data.json`, which the agent updates alongside the SQL dump on every save. To view it on GitHub:

1. Open **Settings → Pages** in your repository.
2. Set **Source** to **Deploy from a branch**, choose your default branch and the `/docs` folder, then save.
3. Open `https://<your-username>.github.io/<repository-name>/` after the first collection run.

The page groups repositories by category and has search, category filter, tags, install commands with copy buttons, stars/language/license and collection date. A **Saved JSON** section shows the exact `docs/data.json` content used to render the cards. It needs no PHP or database and updates automatically because the workflow commits `docs/data.json`.

## Frontend control panel

The **Project control** panel on the page can manage the whole project from the browser:

1. Create a fine-grained GitHub token for this repository with **Contents: read/write** and **Actions: read/write**.
2. Enter owner, repository, branch and token, then click **Save settings** and **Test connection**. The values stay in this browser's `localStorage`; the token is never sent anywhere except `api.github.com`.
3. **Load training.json** reads the profile into the editor. Edit it and click **Save training.json** to commit it; the push trigger starts Agent run automatically.
4. **Run agent**, **Dry run**, **Refresh runs**, **Refresh data** and **Load SQL** dispatch workflows, show recent run status, reload the page data and display `data/collected_repos.sql`.

Anyone with access to that browser can use the token. Remove it from browser storage if you no longer want frontend control.

## Categories

Every record goes into exactly one category table. `repo_index` enforces cross-table uniqueness by link.

| Category | Slug | Table | Default focus |
|---|---|---|---|
| Design | `design` | `repositories_design` | UI kits, design systems, CSS/animation, icons, Figma, templates |
| Coding | `coding` | `repositories_coding` | Frameworks, libraries, CLIs, compilers, DevOps, backend, testing |
| AI | `ai` | `repositories_ai` | ML, deep learning, LLMs, agents, vision, NLP, datasets, model tooling |
| Other | `other` | `repositories_other` | Matches the profile but no other category passed the threshold |

Classification scores each category rule against real GitHub topics, README text, description and language. Weighted scoring is `3 x topic matches + 1 x keyword matches + 2 x language match`. The highest score above the category threshold wins; ties are broken in rule order. If nothing passes, the repository goes to `other`.

Custom categories can be added to `training.json`. Each valid slug gets its own table in the generated SQL and its own section in the GitHub Pages frontend. `other` cannot be removed.

## GitHub setup

1. Push this repository to GitHub.
2. In **Settings → Actions → General**, allow Actions and read/write workflow permissions.
3. Optional: add `GH_API_TOKEN` (fine-grained token) for higher GitHub API limits.
4. Enable the workflows in `.github/workflows/`. `agent-run.yml` has the push trigger, hourly cron and `workflow_dispatch`; `dry-run.yml` is manual; `tests.yml` runs pytest on push and pull requests. Both agent workflows use the same concurrency group so only one agent job runs at a time.
5. Enable GitHub Pages on the `/docs` folder to see the frontend. Import `data/collected_repos.sql` into MySQL if you also want a database copy.

No server, API keys, dispatch tokens or external setup are required for collection.

## Triggering a run

- Automatic: push `training.json` or the workflow file, or wait for the hourly cron (subject to `run_interval_hours`).
- Manual: run the **Agent run** workflow with `workflow_dispatch`.
- Preview only: run the **Dry run** workflow and open `data/previews/dry_run.json`.

## Local development

```
python -m pip install -r requirements.txt
python -m pytest -q
python -m agent.run
python -m agent.dry_run
```

Both commands use `training.json` and write under `data/`. `RKA_TRAINING_FILE` and `RKA_SQL_FILE` override the profile path and SQL output path. `.env` is ignored by git.

## Tests

`tests/` covers discovery filters and exclusions, per-run/day/category limits, record validation, classification including fallback and tie break, training version changes, GitHub client retries and headers, SQL schema/insert/deduplication, and dry runs that write no records.

## Honest limits

- GitHub scheduled workflows can start several minutes late. In public repositories, scheduled workflows are paused after **60 days without repository activity**; the SQL commits from each run count as activity.
- The profile's run interval cannot be shorter than the hourly cron schedule.
- GitHub Actions minutes are limited on private repositories.
- GitHub Search API rate limits (including secondary limits) apply; the agent backs off and retries rather than bypassing them.
- The workflow needs `contents: write` permission and an unprotected default branch to commit `data/`.
- The SQL dump is generated for MySQL/MariaDB with `utf8mb4`; importing into another database engine is not supported.

## License

MIT — see [LICENSE](LICENSE).
