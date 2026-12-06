"""Integration fixes on top of the saved-restaurants and follows feature.

These check what the pages actually show, using the isolated test database
and the fixtures from tests/test_social.py.
"""

from tests.test_social import (FOLLOW_URL, SAVE_URL, SAVED_PAGE_URL, USERS_PAGE_URL,  # noqa: F401
                               _post, data, login, logged_in)


def page(client, url):
    response = client.get(url)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_saved_by_counts_each_user_once_on_the_restaurant_page(logged_in, data):
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="favorites")
    _post(logged_in, SAVE_URL, restaurant_id=data.rest_a, list_type="want_to_try")
    html = page(logged_in, f"/restaurants/{data.rest_a}")
    assert "1 BiteLog user<" in html and "2 BiteLog users" not in html


def test_restaurant_page_keeps_rating_breakdown_for_signed_in_users(logged_in, data):
    html = page(logged_in, f"/restaurants/{data.rest_a}")
    assert "Rating breakdown" in html and "Recent reviews" in html and "Save to list" in html


def test_saving_shows_feedback_and_the_restaurant_is_listed(logged_in, data):
    response = logged_in.post(SAVE_URL, data={
        "csrf_token": "test-csrf-token", "restaurant_id": data.rest_a,
        "list_type": "want_to_try", "next": f"/restaurants/{data.rest_a}?"}, follow_redirects=True)
    html = response.get_data(as_text=True)
    assert "Restaurant saved." in html and "Remove from Want to try" in html
    assert "Test Restaurant a" in page(logged_in, SAVED_PAGE_URL + "?list_type=want_to_try")
    assert "Test Restaurant a" not in page(logged_in, SAVED_PAGE_URL + "?list_type=favorites")


def test_users_page_shows_names_follower_counts_and_search(logged_in, data):
    _post(logged_in, FOLLOW_URL, following_id=data.other)
    html = page(logged_in, USERS_PAGE_URL)
    assert "Test Other" in html and "1 follower<" in html and "Unfollow Test Other" in html
    assert "Test Other" in page(logged_in, USERS_PAGE_URL + "?q=Test%20Other")
    assert "Test Third" not in page(logged_in, USERS_PAGE_URL + "?q=Test%20Other")


def test_follow_keeps_the_search_after_redirect(logged_in, data):
    response = _post(logged_in, FOLLOW_URL, following_id=data.third, next="/users?q=Test")
    assert response.headers["Location"] == "/users?q=Test"


def test_redirect_target_must_stay_on_this_site(logged_in, data):
    for target in ("/" + chr(92) + "evil.example", "//evil.example", "https://evil.example/"):
        response = _post(logged_in, FOLLOW_URL, following_id=data.third, next=target)
        assert response.headers["Location"].startswith("/users"), target
        assert "evil" not in response.headers["Location"]


def test_signed_out_visitors_are_sent_to_login(client):
    for url in (SAVED_PAGE_URL, USERS_PAGE_URL):
        response = client.get(url)
        assert response.status_code == 303 and "/auth/login" in response.headers["Location"]
