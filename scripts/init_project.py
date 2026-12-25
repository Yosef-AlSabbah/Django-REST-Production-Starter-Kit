#!/usr/bin/env python3
"""
Turn a fresh copy of the template into your own project.

    python3 scripts/init_project.py "Order Service"

Sets the project name everywhere, replaces the files that describe the template,
and removes itself. Needs nothing but Python 3.9 or later. Review the result with
git before committing it.
"""

import argparse
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_NAME = "Django REST Starter"
TEMPLATE_SLUG = "django-rest-starter"
TEMPLATE_DESCRIPTION = "Django REST Framework project template"

NAMED_FILES = (
    ".devcontainer/devcontainer.json",
    ".env",
    ".env.example",
    "core/settings/config.py",
    "docker-compose.dev.yml",
    "docker-compose.yml",
    "docs/configuration.md",
    "pyproject.toml",
    "uv.lock",
)
# These describe the template or point to its maintainer and issue tracker.
TEMPLATE_FILES = (
    ".github/CODEOWNERS",
    ".github/ISSUE_TEMPLATE",
    ".github/workflows/template.yml",
    "CODE_OF_CONDUCT.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "SUPPORT.md",
    "docs/using-the-template.md",
    "scripts/init_project.py",
    "tests/test_init_project.py",
)
EXAMPLE_FILES = ("notes", "tests/test_notes.py")
EXAMPLE_LINES = {
    "core/settings/base.py": '    "notes",\n',
    "core/urls.py": '    path("notes/", include("notes.urls")),\n',
}

README = """\
# {name}

A REST API built with Django REST Framework.

## Development

You need Docker with the Compose plugin, and Make.

```bash
make up
```

```bash
make superuser
```

The API documentation is at <http://localhost:8000/api/docs/> and the admin at
<http://localhost:8000/admin/>. Run `make` to list all commands, and `make test` before
pushing. Settings are described in [docs/configuration.md](docs/configuration.md).

## Deployment

```bash
make env
```

Edit `.env`: set `ALLOWED_HOSTS`, `FRONTEND_URL` and the email server. Then:

```bash
make prod-up
```
"""
CHANGELOG = "# Changelog\n\n## Unreleased\n"


def slugify(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Turn a fresh copy of the template into your own project."
    )
    parser.add_argument("name", help='name for people, such as "Order Service"')
    parser.add_argument(
        "--slug", help="name for containers and volumes; derived from the name"
    )
    parser.add_argument(
        "--remove-example", action="store_true", help="delete the notes app"
    )
    parser.add_argument(
        "--force", action="store_true", help="run despite uncommitted changes"
    )
    arguments = parser.parse_args()

    # The name is written into Python, TOML, YAML and .env files.
    if not re.fullmatch(r"\w[\w .\-]*", arguments.name):
        parser.error("the name may contain letters, digits, spaces and . _ - only")
    if arguments.slug is None:
        arguments.slug = slugify(arguments.name)
        if not arguments.slug:
            parser.error("no slug can be derived from this name; pass --slug")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", arguments.slug):
        parser.error("the slug may contain lowercase letters, digits and hyphens only")
    return arguments


def has_uncommitted_changes() -> bool:
    if not (ROOT / ".git").exists() or not shutil.which("git"):
        return False
    status = subprocess.run(
        ["git", "status", "--porcelain"],  # noqa: S607
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return bool(status.stdout.strip())


def replace(path: str, *replacements: "tuple[str, str]") -> None:
    file = ROOT / path
    if file.exists():
        text = file.read_text(encoding="utf-8")
        for old, new in replacements:
            text = text.replace(old, new)
        file.write_text(text, encoding="utf-8")


def remove(path: str) -> None:
    target = ROOT / path
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink(missing_ok=True)


def main() -> int:
    arguments = parse_arguments()

    if TEMPLATE_SLUG not in (ROOT / "pyproject.toml").read_text(encoding="utf-8"):
        print("This project already has a name.", file=sys.stderr)
        return 1
    if has_uncommitted_changes() and not arguments.force:
        print("Commit or stash your changes first, or pass --force.", file=sys.stderr)
        return 1

    for path in NAMED_FILES:
        replace(
            path,
            (TEMPLATE_NAME, arguments.name),
            (TEMPLATE_SLUG, arguments.slug),
            (TEMPLATE_DESCRIPTION, f"{arguments.name} API"),
        )
    if arguments.remove_example:
        for path, line in EXAMPLE_LINES.items():
            replace(path, (line, ""))
        for path in EXAMPLE_FILES:
            remove(path)

    (ROOT / "README.md").write_text(
        README.format(name=arguments.name), encoding="utf-8"
    )
    (ROOT / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    (ROOT / "LICENSE").rename(ROOT / "LICENSE-TEMPLATE")
    for path in TEMPLATE_FILES:
        remove(path)

    print(f"The project is now {arguments.name} ({arguments.slug}).")
    print("Next: review the changes with git, add your own LICENSE, run make up.")
    print("Keep LICENSE-TEMPLATE; it covers the code that came from the template.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
