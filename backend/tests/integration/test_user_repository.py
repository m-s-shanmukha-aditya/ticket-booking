import pytest

from app.domain.errors import EmailAlreadyRegistered
from app.repositories.user_repository import UserRepository


def test_add_then_get_by_id_and_email(db_session, make_user):
    repository = UserRepository(db_session)
    user = make_user()

    added = repository.add(user)
    found_by_id = repository.get_by_id(added.id)
    found_by_email = repository.get_by_email("alice@example.com")

    assert found_by_id is user
    assert found_by_email is user


def test_get_by_email_ignores_case(db_session, make_user):
    repository = UserRepository(db_session)
    user = make_user(email="Alice@Example.com")
    repository.add(user)

    assert repository.get_by_email("aLiCe@eXaMpLe.CoM") is user


def test_add_stores_email_in_lowercase(db_session, make_user):
    repository = UserRepository(db_session)
    user = make_user(email="Alice@Example.com")

    repository.add(user)

    assert user.email == "alice@example.com"


def test_unknown_id_and_email_return_none(db_session):
    repository = UserRepository(db_session)

    assert repository.get_by_id(999999) is None
    assert repository.get_by_email("unknown@example.com") is None


def test_duplicate_email_differing_only_in_case_is_rejected(db_session, make_user):
    repository = UserRepository(db_session)
    repository.add(make_user(email="alice@example.com"))

    with pytest.raises(EmailAlreadyRegistered):
        repository.add(make_user(email="ALICE@example.com"))
