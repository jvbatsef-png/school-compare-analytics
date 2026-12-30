"""When schools.json cannot be loaded, both pages say so, send no event, and recover on retry."""
import pytest

from tests.site_helpers import events_named
from tests.test_site_search import card_ids

MESSAGE = "We couldn't load the schools. Please try again."
FAILURES = {
    "http error": "Promise.resolve(new Response('Server error', {status: 500}))",
    "error status with a valid body": "Promise.resolve(new Response('[]', {status: 404}))",
    "network down": "Promise.reject(new TypeError('Failed to fetch'))",
    "broken file": "Promise.resolve(new Response('not json', {status: 200}))",
}


def failing(kind: str) -> str:
    """Init script: schools.json fails while window.schoolsDown is true."""
    return f"""window.schoolsDown = true;
        const realFetch = window.fetch;
        window.fetch = (url, ...rest) => window.schoolsDown && String(url).endsWith('schools.json')
            ? {FAILURES[kind]} : realFetch(url, ...rest);"""


def submit(page):
    page.click("#search-form button[type=submit]")


@pytest.mark.parametrize("kind", FAILURES)
@pytest.mark.parametrize("path", ["index.html", "index.html?q=a", "school.html?id=any"])
def test_message_on_page_load(open_page, path, kind):
    page = open_page(path, init_scripts=(failing(kind),))
    page.wait_for_selector("#load-error", state="visible")
    assert page.inner_text("#load-error") == MESSAGE
    assert page.get_attribute("#load-error", "role") == "alert"


def test_failed_search_sends_no_event(open_page):
    page = open_page("index.html", init_scripts=(failing("http error"),))
    page.wait_for_selector("#load-error", state="visible")
    submit(page)
    page.wait_for_timeout(200)
    assert page.is_visible("#load-error")
    assert not events_named(page, "search")
    assert not events_named(page, "view_search_results")


def test_search_recovers_without_a_reload(open_page):
    page = open_page("index.html", init_scripts=(failing("http error"),))
    page.wait_for_selector("#load-error", state="visible")
    page.evaluate("window.schoolsDown = false")
    submit(page)
    page.wait_for_selector("#results .card")
    assert page.is_hidden("#load-error")
    assert len(card_ids(page)) == 200
    assert len(events_named(page, "search")) == 1
    # The location list failed to fill on page load; the retry fills it, once.
    options = page.eval_on_selector_all("#location option", "els => els.map(e => e.value)")
    assert len(options) > 1
    assert len(options) == len(set(options))
    submit(page)
    page.wait_for_function("() => dataLayer.filter(i => i.event === 'search').length === 2")
    assert page.locator("#location option").count() == len(options)


def test_school_page_failure_is_not_reported_as_unknown_school(open_page):
    page = open_page("school.html?id=any", init_scripts=(failing("http error"),))
    page.wait_for_selector("#load-error", state="visible")
    assert page.is_hidden("#not-found")
    assert page.is_hidden("#profile")
    assert not events_named(page, "school_profile_view")
