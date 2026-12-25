# Contributing

Thank you for helping to improve this template.

## Before you start

The template is copied into other projects, so every addition is code that its users
have to maintain. A change fits when most new APIs would need it, or when it is
optional and costs nothing while unused.

| You want to | Do this |
| --- | --- |
| Ask a question | See [SUPPORT.md](SUPPORT.md) |
| Report a bug | Open a bug report with the steps to reproduce it |
| Report a vulnerability | Follow [SECURITY.md](SECURITY.md); do not open an issue |
| Suggest a feature | Open a feature request before writing code |
| Fix a bug or the documentation | Open a pull request |
| Add a dependency | Open an issue first |

## Setup

You need Docker with the Compose plugin, and Make.

```bash
make up
```

For editor support and the commit hooks, also install
[uv](https://docs.astral.sh/uv/getting-started/installation/) and run:

```bash
uv sync
```

```bash
uv run pre-commit install
```

## Checks before pushing

```bash
make lint
```

```bash
make test
```

CI runs the same checks, and also starts the production stack.

## Testing

- Test behaviour through the API where you can, rather than internal functions.
- A bug fix comes with a test that fails without it.
- Tests use PostgreSQL. Do not mock the database.
- If you change a container file, start both stacks: `make up`, then
  `make env prod-up`.

## Rules of the code

- Ruff decides style. Do not add exceptions without a comment that says why.
- New environment variables go in `core/settings/config.py`, `.env.example` and
  `docs/configuration.md`. A value that is unsafe in production must be refused by
  `production_problems`.
- Development must keep working without a `.env` file.
- Production code must not depend on development packages.
- Comments explain reasons, not what the code does.
- Record changes that users notice in `CHANGELOG.md`.

## Pull requests

Keep each pull request to one subject, and describe what changed and how you tested
it. Say so if existing projects would need to act.

## Licensing

Contributions are accepted under the [MIT License](LICENSE) of this project. You keep
your copyright, and there is no contributor license agreement to sign. Submit only
work you have the right to contribute.
