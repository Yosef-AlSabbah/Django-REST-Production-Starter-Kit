import shutil
import subprocess
import sys

import pytest

from core.settings.config import BASE_DIR
from scripts.init_project import slugify

IGNORED = shutil.ignore_patterns(
    ".git", ".venv", "venv", ".env", "*_cache", "__pycache__", "media", "staticfiles"
)


@pytest.fixture
def copy(tmp_path):
    return shutil.copytree(BASE_DIR, tmp_path / "project", ignore=IGNORED)


def run(directory, *arguments):
    return subprocess.run(
        [sys.executable, *arguments],
        cwd=directory,
        capture_output=True,
        text=True,
        check=False,
    )


def remaining(directory, *words):
    return [
        str(path.relative_to(directory))
        for path in directory.rglob("*")
        if path.is_file()
        and path.name != "LICENSE-TEMPLATE"
        and any(word in path.read_text(errors="ignore") for word in words)
    ]


@pytest.mark.parametrize("options", [[], ["--remove-example"]])
def test_no_trace_of_the_template_remains(copy, options):
    result = run(copy, "scripts/init_project.py", "Order Service", *options)

    assert result.returncode == 0, result.stderr
    assert remaining(copy, "Django REST Starter", "django-rest-starter", "Yosef") == []
    assert 'name = "order-service"' in (copy / "pyproject.toml").read_text()
    assert 'PROJECT_NAME="Order Service"' in (copy / ".env.example").read_text()
    assert (copy / "LICENSE-TEMPLATE").exists()
    assert (copy / "notes").exists() is (options == [])

    check = run(copy, "manage.py", "check", "--settings=core.settings.test")
    assert check.returncode == 0, check.stderr


def test_removing_the_example_leaves_no_reference(copy):
    run(copy, "scripts/init_project.py", "Order Service", "--remove-example")

    assert remaining(copy, '"notes', "from notes") == []


def test_a_named_project_is_left_alone(copy):
    pyproject = copy / "pyproject.toml"
    pyproject.write_text(pyproject.read_text().replace("django-rest-starter", "mine"))

    result = run(copy, "scripts/init_project.py", "Order Service")

    assert result.returncode == 1
    assert (copy / "SECURITY.md").exists()


@pytest.mark.parametrize(
    "arguments",
    [['Order "Service"'], ["$(id)"], ["API", "--slug", "Bad_Slug"], ["متجر"]],
)
def test_unsafe_names_are_refused(copy, arguments):
    assert run(copy, "scripts/init_project.py", *arguments).returncode == 2


def test_names_in_other_scripts_need_a_slug(copy):
    result = run(copy, "scripts/init_project.py", "متجر", "--slug", "store")

    assert result.returncode == 0, result.stderr
    assert "متجر" in (copy / "core/settings/config.py").read_text()


@pytest.mark.parametrize(
    ("name", "slug"),
    [("Order Service", "order-service"), ("Café  API 2.0", "cafe-api-2-0")],
)
def test_slugify(name, slug):
    assert slugify(name) == slug
