# Contributing

The full process is described in section 12 of the
[SRS](docs/SPEC.en.md). In short:

1. Every change starts with an issue. Tasks from the SRS keep their ID
   in the title: `T-102: Refresh-token rotation with reuse detection`.
2. One issue, one branch: `feat/42-refresh-rotation`,
   `fix/57-hold-expiry`, `chore/1-repo-skeleton`.
3. Commits follow [Conventional Commits](https://www.conventionalcommits.org/):
   `feat(auth): rotate refresh tokens`, with `Refs #42` in the body.
4. Open a draft pull request after the first commit. The description
   follows the template and contains `Closes #42`.
5. Before review, run `make check`. CI must be green.
6. Pull requests are merged with squash merge only. The PR title becomes
   the commit message on `main`.

## Local setup

```bash
make install
make hooks
```

pre-commit runs ruff, mypy and file checks on every commit. If a hook
fixes a file, add it again and repeat the commit.
