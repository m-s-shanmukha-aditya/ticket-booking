import pytest

from app.domain.errors import EmailAlreadyRegistered
from app.repositories.user_repository import UserRepository


def test_add_assigns_an_id_and_returns_the_same_user(db_session, make_user):
    repository = UserRepository(db_session)
    user = make_user()

    added = repository.add(user)

    assert added is user
    assert added.id is not None


def test_added_user_is_found_by_id_and_email_after_a_reload(db_session, make_user):
    repository = UserRepository(db_session)
    user_id = repository.add(make_user()).id
    db_session.commit()
    db_session.expunge_all()  # force real reads from the database

    by_id = repository.get_by_id(user_id)
    by_email = repository.get_by_email("alice@example.com")

    assert by_id is not None
    assert by_id.email == "alice@example.com"
    assert by_email is not None
    assert by_email.id == user_id


def test_get_by_email_ignores_case(db_session, make_user):
    repository = UserRepository(db_session)
    repository.add(make_user(email="Alice@Example.com"))

    found = repository.get_by_email("aLiCe@eXaMpLe.CoM")

    assert found is not None
    assert found.name == "Alice"


def test_unknown_id_and_email_return_none(db_session):
    repository = UserRepository(db_session)

    assert repository.get_by_id(999999) is None
    assert repository.get_by_email("unknown@example.com") is None


def test_add_does_not_commit(db_session, make_user):
    repository = UserRepository(db_session)
    user_id = repository.add(make_user()).id

    db_session.rollback()

    assert repository.get_by_id(user_id) is None


@pytest.mark.parametrize(
    "duplicate_email",
    ["alice@example.com", "ALICE@example.com"],
    ids=["same-case", "different-case"],
)
def test_duplicate_email_is_rejected(db_session, make_user, duplicate_email):
    repository = UserRepository(db_session)
    repository.add(make_user(email="alice@example.com"))

    with pytest.raises(EmailAlreadyRegistered):
        repository.add(make_user(email=duplicate_email))


def test_session_is_still_usable_after_a_duplicate_email(db_session, make_user):
    repository = UserRepository(db_session)
    repository.add(make_user(email="alice@example.com"))

    with pytest.raises(EmailAlreadyRegistered):
        repository.add(make_user(email="ALICE@example.com"))

    assert repository.get_by_email("alice@example.com") is not None