# Using the template

## Naming your project

Run this once, in a fresh copy:

```bash
python3 scripts/init_project.py "Order Service"
```

It needs only Python 3.9 or later. Two values name the project:

- `PROJECT_NAME` is for people. It appears in the API documentation and the admin.
- `PROJECT_SLUG` is for machines. It prefixes containers, volumes, images and cache
  keys. It is derived from the name; pass `--slug` to choose it yourself, for example
  when the name is not written in Latin letters.

| Option | Effect |
| --- | --- |
| `--slug order-service` | Use this slug |
| `--remove-example` | Delete the `notes` app and its tests |
| `--force` | Run even though there are uncommitted changes |

Choose the slug before the first deployment. Changing it later starts the stack with
new, empty volumes.

The Python package stays `core`. It is an internal name, and keeping it makes later
changes to the template easier to compare.

## What happens to each file

The script handles the files that describe this template rather than your project:

| File | Result | What you should do |
| --- | --- | --- |
| `README.md` | Replaced with a short one | Describe your project |
| `CHANGELOG.md` | Emptied | |
| `LICENSE` | Renamed to `LICENSE-TEMPLATE` | Add your own `LICENSE`. Keep the renamed file: the MIT license asks that its notice stays with the code |
| `SECURITY.md`, `SUPPORT.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` | Deleted | Write your own if the project is public |
| `.github/CODEOWNERS`, `.github/ISSUE_TEMPLATE/` | Deleted | Add your own if you use them |
| `.github/workflows/template.yml`, `scripts/init_project.py` and its test | Deleted | |
| This guide | Deleted | |

Everything else works unchanged in your project, including `.editorconfig`,
`.pre-commit-config.yaml`, `.github/dependabot.yml`,
`.github/PULL_REQUEST_TEMPLATE.md`, and the CI and security workflows.

## Following later changes

A project made from the template is a copy, without a link to it. Read the
[changelog](../CHANGELOG.md) of the template from time to time, and apply entries marked
Security.
