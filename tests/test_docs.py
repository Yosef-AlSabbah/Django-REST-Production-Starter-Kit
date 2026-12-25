import re

import pytest

from core.settings.config import BASE_DIR, Settings

DOCUMENTS = [
    *BASE_DIR.glob("*.md"),
    *BASE_DIR.glob("docs/*.md"),
    *BASE_DIR.glob(".github/*.md"),
]


@pytest.mark.parametrize("name", Settings.model_fields)
def test_every_variable_is_documented(name):
    assert f"`{name}`" in (BASE_DIR / "docs/configuration.md").read_text()


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda path: path.name)
def test_relative_links_resolve(document):
    for target in re.findall(r"\]\(([^)#\s]+)[^)]*\)", document.read_text()):
        if not target.startswith("http"):
            assert (document.parent / target).exists(), target
