# Using the template

## Naming your project

Two values name the project:

- `PROJECT_NAME` is for people. It appears in the API documentation and the admin.
- `PROJECT_SLUG` is for machines. It prefixes containers, volumes, images and cache
  keys. Use lowercase letters, digits and hyphens.

Set both in `.env.example` and in `.env`, which `make env` creates from it. To change
the defaults for everyone, replace `Django REST Starter` and `django-rest-starter`
throughout the repository.

Choose the slug before the first deployment. Changing it later starts the stack with
new, empty volumes.

The Python package stays `core`. It is an internal name, and keeping it makes later
changes to the template easier to compare.

## Files to replace

A repository made from the template contains every file of the template. Some of them
describe this project, not yours:

| File | What to do |
| --- | --- |
| `README.md` | Rewrite for your project |
| `LICENSE` | Choose your own license. Keep the original MIT notice, for example as `LICENSE-TEMPLATE`, because your project contains code covered by it |
| `CHANGELOG.md` | Empty it |
| `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SUPPORT.md` | Edit or delete |
| `SECURITY.md` | Edit. It tells people how to report vulnerabilities |
| `.github/CODEOWNERS` | Replace the owner, or delete |
| `.github/ISSUE_TEMPLATE/`, `.github/PULL_REQUEST_TEMPLATE.md` | Edit or delete |

Keep `.editorconfig`, `.pre-commit-config.yaml`, `.github/dependabot.yml` and
`.github/workflows/`; they work in any repository made from the template.
