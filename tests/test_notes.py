import pytest
from django.contrib.auth import get_user_model

from notes.models import Note
from notes.tasks import email_summary

pytestmark = pytest.mark.django_db
URL = "/api/v1/notes/"


@pytest.fixture
def note(user):
    return Note.objects.create(owner=user, title="Groceries", body="Milk")


@pytest.fixture
def foreign_note():
    other = get_user_model().objects.create_user("other@example.com")
    return Note.objects.create(owner=other, title="Private")


def test_login_is_required(api):
    assert api.get(URL).status_code == 401


def test_created_notes_belong_to_the_current_user(user_api, user, foreign_note):
    response = user_api.post(URL, {"title": "New", "owner": foreign_note.owner_id})

    assert response.status_code == 201
    assert Note.objects.get(pk=response.json()["data"]["id"]).owner == user


def test_title_is_required(user_api):
    response = user_api.post(URL, {"body": "No title"})

    assert response.status_code == 400
    assert "title" in response.json()["errors"]


def test_list_contains_only_own_notes(user_api, note, foreign_note):
    body = user_api.get(URL).json()

    assert [item["id"] for item in body["data"]] == [note.pk]
    assert body["meta"]["pagination"]["count"] == 1


@pytest.mark.parametrize("method", ["get", "patch", "delete"])
def test_foreign_notes_look_nonexistent(user_api, foreign_note, method):
    response = getattr(user_api, method)(f"{URL}{foreign_note.pk}/")

    assert response.status_code == 404
    assert Note.objects.filter(pk=foreign_note.pk).exists()


def test_filter_search_and_order(user_api, user, note):
    Note.objects.create(owner=user, title="Archive", is_archived=True)

    def titles(**query):
        return [item["title"] for item in user_api.get(URL, query).json()["data"]]

    assert titles(is_archived="false") == ["Groceries"]
    assert titles(search="milk") == ["Groceries"]
    assert titles(ordering="title") == ["Archive", "Groceries"]


def test_update_and_delete(user_api, note):
    url = f"{URL}{note.pk}/"

    assert user_api.patch(url, {"title": "Changed"}).status_code == 200
    note.refresh_from_db()
    assert note.title == "Changed"
    assert user_api.delete(url).status_code == 204
    assert not Note.objects.exists()


def test_long_notes_are_refused(user_api):
    response = user_api.post(URL, {"title": "Long", "body": "x" * 10_001})

    assert response.status_code == 400


def test_summary_is_emailed_without_user_content(user_api, note, mailoutbox):
    response = user_api.post(f"{URL}email_summary/")

    assert response.status_code == 202
    message = mailoutbox[0]
    assert message.to == ["user@example.com"]
    assert "Notes: 1" in message.body
    assert note.title not in message.subject + message.body
    assert note.body not in message.subject + message.body


def test_summary_emails_are_limited(user_api):
    statuses = [user_api.post(f"{URL}email_summary/").status_code for _ in range(6)]

    assert statuses == [202] * 5 + [429]


def test_summary_task_ignores_deleted_users(user, mailoutbox):
    pk = user.pk
    user.delete()

    email_summary.delay(pk)

    assert not mailoutbox


def test_list_uses_a_constant_number_of_queries(
    user_api, user, django_assert_num_queries
):
    Note.objects.bulk_create(Note(owner=user, title=str(n)) for n in range(5))

    with django_assert_num_queries(2):  # count and page
        user_api.get(URL)
