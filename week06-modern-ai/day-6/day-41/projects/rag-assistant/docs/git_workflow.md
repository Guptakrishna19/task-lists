# Git Branch & PR Workflow

Every daily assignment must be developed on its own feature branch created from an updated `dev` branch using `git switch -c feat/dayXX`.

Make focused commits per deliverable, push with `git push -u origin feat/dayXX`, and open a pull request into `dev` for mentor review.

Never commit virtual environments (`.venv/`), large dataset folders (`data/`), compiled caches (`__pycache__/`), or local secret files (`.env`). Verify `.gitignore` blocks them before running `git add`.

To undo an uncommitted edit in a single file, use `git restore <path>`. Do not push new commits expecting them to join an already-merged pull request.
