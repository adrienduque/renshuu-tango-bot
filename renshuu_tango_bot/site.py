"""Driving renshuu in the Edge or Chrome browser already on the computer.

Everything that depends on the pages of renshuu (addresses, ids, classes and
JavaScript functions) is in this file: it is the only one to fix if the site
changes.
"""

import functools
import logging
import time
import unicodedata
from dataclasses import dataclass
from urllib.parse import urlsplit

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright

from .browser import LoginBrowser, find_browser
from .config import WORD_FILTERS
from .words import Word

logger = logging.getLogger(__name__)

LOGIN_PAGE = "https://www.renshuu.org/index.php?page=user/login"
HOME_PAGE = "https://app.renshuu.org/"
NEW_LIST_PAGE = "index.php?page=custom/list_edit&booktype=vocab&action=new"
TIMEOUT_MS = 30_000

# A new list needs at least one word. The same word is used to open the window
# that shows the user's lists.
FIRST_WORD, FIRST_WORD_ID = "言葉", "242"

IS_LOGGED_IN = """
() => typeof sendLookupKanji === 'function' && typeof loadAdd === 'function'
  && !document.querySelector('#login_form')
  && !!document.querySelector('[onclick*="logout=1"]')
"""

# The site sends the value of the "Filter words" menu with each kanji. The menu
# is marked, so that the old one is never mistaken for the new one.
OPEN_KANJI = """
([kanji, filter]) => {
  const menu = document.querySelector('#kword_filter');
  if (menu) {
    menu.value = filter;
    menu.dataset.old = '1';
  }
  sendLookupKanji(kanji);
}
"""
KANJI_IS_READY = "() => !!document.querySelector('#kword_filter:not([data-old])')"

# renshuu may answer with another kanji when it does not know the one asked.
SHOWN_KANJI = """
() => (document.querySelector('#kword_filter').getAttribute('onchange')
  .match(/sendLookupKanji\\(\\s*['"](.+?)['"]/) || [])[1] || ''
"""

LIST_TABS = """
() => [...document.querySelectorAll('#dict_rel_words .tabbody')]
  .map(tab => ({id: tab.id, reading: tab.dataset.label || ''}))
"""

OPEN_TAB_PAGE = """
([tabId, page]) => {
  const menu = document.getElementById(tabId).querySelector('.pager select');
  menu.value = String(page);
  menu.dispatchEvent(new Event('change'));
}
"""
TAB_PAGE_IS_READY = """
([tabId, page]) => {
  const tab = document.getElementById(tabId);
  const pager = tab && tab.querySelector('.pager');
  return !!pager && Number(pager.dataset.current) === page
    && !!tab.querySelector('[id^="termbox"]');
}
"""

# The title of a word is "会/かい", or only "たまたま" when the word is usually
# written in kana. A note says when the kanji are not the usual ones.
READ_TAB_PAGE = """
tabId => {
  const tab = document.getElementById(tabId);
  const text = element => element ? element.textContent.trim() : '';
  const words = [...tab.querySelectorAll('[id^="termbox"]')].map(box => {
    const title = box.querySelector('span[style*="133%"]');
    const [written, reading = ''] = text(title).split('/');
    const count = text(box.querySelector('[onclick^="popShowReibun"]')).match(/\\(([^)]*)\\)/);
    return {
      id: box.id.slice('termbox'.length),
      written: written.trim(),
      reading: reading.trim(),
      sentences: count ? Number(count[1].replace(/\\D/g, '')) : 0,
      word_type: text(box.querySelector('.dgrey')),
      alternate: /alternate kanji/i.test(text(box.querySelector('.sett_hint'))),
    };
  });
  const menu = tab.querySelector('.pager select');
  return {words, pages: menu ? menu.options.length : 1};
}
"""

CLOSE_ADD_WINDOW = """
() => document.querySelectorAll('#load_add_modal').forEach(window => {
  const cross = window.querySelector('.fa-times');
  if (cross) cross.click();
  window.remove();
})
"""
OPEN_ADD_WINDOW = """
id => loadAdd(document.querySelector('#dict_rel_words') || document.body, id, 'vocab')
"""

# The same window also shows the schedules of the user: they have no such box.
READ_LISTS = """
() => [...document.querySelectorAll('#load_add_modal [id^="mark_ccheck_"]')].map(box => {
  const row = box.closest('[id^="clesson_"]');
  const name = row.querySelector('.tlnk');
  const group = document.querySelector(
    `#load_add_modal .la_parent[data-sid="${row.dataset.sid}"] > u`);
  return {
    id: row.id.slice('clesson_'.length),
    name: name ? name.textContent.trim() : '',
    group: group ? group.textContent.trim() : '(no group)',
    words: Number(box.dataset.tcount) || 0,
  };
})
"""


READ_SETS = """
() => [...document.querySelectorAll('#grouping option')]
  .map(option => ({value: option.value, name: option.textContent.trim()}))
"""
NEW_SET = "_newgroup"
NO_SET = "(Assorted Lists)"  # how renshuu calls the lists that are not in a set


class SiteError(Exception):
    """The site did not behave as expected. Trying again may work."""


class BrowserLost(Exception):
    """The browser is closed or missing: nothing more can be done."""


class LoggedOut(Exception):
    """The user is no longer logged in to renshuu."""


@dataclass(frozen=True)
class WordList:
    id: str
    name: str
    group: str
    words: int


def same_name(first: str, second: str) -> bool:
    def normal(name):
        return " ".join(unicodedata.normalize("NFKC", name).split()).casefold()

    return normal(first) == normal(second)


def _may_be_logged_in(address: str) -> bool:
    """False on the login page and on the pages of Google or Apple."""
    hosts = {urlsplit(page).hostname for page in (LOGIN_PAGE, HOME_PAGE)}
    return urlsplit(address).hostname in hosts and "user/login" not in address


def _site_action(method):
    """Turn the errors of Playwright into the ones of this file."""

    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except BrowserError as error:
            if self.is_closed():
                raise BrowserLost("the browser was closed") from error
            raise SiteError(str(error).splitlines()[0]) from error

    return wrapper


class Site:
    def __init__(self, delay_seconds: float):
        self._delay = delay_seconds
        self._last_action = 0.0
        self._window = None  # the browser window in which the user logs in
        self._program = None
        self._browser = None
        self._page = None
        self._user_filter = None  # the choice found on the site
        self._playwright = sync_playwright().start()

    # --- Browser ---

    def open(self) -> str:
        """Open a browser window on the login page and return its name."""
        found = find_browser()
        if not found:
            raise BrowserLost("Microsoft Edge or Google Chrome is needed, and neither was found")
        name, self._program = found
        self._window = LoginBrowser(self._program, LOGIN_PAGE)
        return name

    def wait_for_login(self) -> None:
        """Wait until the user is logged in, then take control of the browser."""
        while True:
            addresses = self._window.addresses()
            if addresses is None:
                raise BrowserLost("the browser was closed before the login")
            if any(_may_be_logged_in(address) for address in addresses) and self._connect():
                return
            time.sleep(1)

    def _connect(self) -> bool:
        """Take control if a tab is logged in to renshuu. If not, let go."""
        try:
            browser = self._playwright.chromium.connect_over_cdp(self._window.url)
        except BrowserError:
            return False  # closing or busy: the next check will tell
        for page in browser.contexts[0].pages:
            try:
                if page.evaluate(IS_LOGGED_IN):
                    self._browser, self._page = browser, page
                    page.set_default_timeout(TIMEOUT_MS)
                    return True
            except BrowserError:
                pass  # this page is changing or closing
        browser.close()  # only disconnects: the window stays open
        return False

    def _close_window(self) -> None:
        if not self._window:
            return
        try:
            browser = self._playwright.chromium.connect_over_cdp(self._window.url)
            browser.new_browser_cdp_session().send("Browser.close")
        except Exception:  # already closed: this is what we want
            pass
        self._window.close()
        self._window = None

    def is_closed(self) -> bool:
        return self._page is None or self._page.is_closed() or not self._browser.is_connected()

    def close(self) -> None:
        self._close_window()
        for close in (self._browser and self._browser.close, self._playwright.stop):
            try:
                if close:
                    close()
            except Exception:  # already closed: this is what we want
                pass

    def hide(self) -> bool:
        """Continue in an invisible browser. The session goes from one browser
        to the other in memory."""
        visible, page = self._browser, self._page
        hidden = None
        try:
            hidden = self._playwright.chromium.launch(
                executable_path=self._program, headless=True
            )
            context = hidden.new_context(
                storage_state=page.context.storage_state(),
                viewport={"width": 1280, "height": 900},
            )
            self._browser, self._page = hidden, context.new_page()
            self._page.set_default_timeout(TIMEOUT_MS)
            self.go_home()
        except (BrowserError, SiteError, BrowserLost, LoggedOut):
            self._browser, self._page = visible, page
            if hidden:
                hidden.close()
            return False
        self._close_window()
        return True

    # --- Moving around ---

    def _wait_turn(self) -> None:
        """Keep the pause chosen by the user between two pages or two words."""
        remaining = self._last_action + self._delay - time.monotonic()
        if remaining > 0:
            self._page.wait_for_timeout(remaining * 1000)
        self._last_action = time.monotonic()

    def _visit(self, address: str) -> None:
        for attempt in range(3):
            try:
                self._page.goto(address, wait_until="domcontentloaded")
                return
            except BrowserError:
                # Often another page that was still opening: let it finish.
                if attempt == 2 or self.is_closed():
                    raise
                self._page.wait_for_timeout(2000)

    @_site_action
    def go_home(self) -> None:
        """Open the home page. Also repairs a page left in an unknown state."""
        self._visit(HOME_PAGE)
        try:
            self._page.wait_for_function(IS_LOGGED_IN, timeout=15_000)
        except BrowserError as error:
            if self.is_closed():
                raise
            raise LoggedOut("renshuu does not show you as logged in") from error

    def _run(self, script: str, argument, answer: str):
        """Run `script` and wait for the answer of the server to `answer`."""
        with self._page.expect_response(lambda response: answer in response.url) as info:
            self._page.evaluate(script, argument)
        if not info.value.ok:
            raise SiteError(f"renshuu answered with error {info.value.status}")
        return info.value

    # --- Words of a kanji ---

    def _open_kanji(self, kanji: str, word_filter: str) -> bool:
        """Open the page of a kanji. Return False if renshuu does not have it."""
        # The menu does not exist yet for the first kanji: the site then uses
        # the last choice of the user, and the kanji must be opened again.
        for _ in range(2):
            self._wait_turn()
            self._run(OPEN_KANJI, [kanji, word_filter], "misc/lookup_kanji")
            try:
                self._page.wait_for_function(KANJI_IS_READY, timeout=10_000)
            except BrowserError:
                if self.is_closed() or not self._page.evaluate(IS_LOGGED_IN):
                    raise
                return False
            shown_filter = self._page.locator("#kword_filter").input_value()
            if self._user_filter is None:
                self._user_filter = shown_filter
            if self._page.evaluate(SHOWN_KANJI) != kanji:
                return False
            if shown_filter == word_filter:
                return True
            logger.info(
                "Changing the word filter to: %s", WORD_FILTERS.get(word_filter, word_filter)
            )
        raise SiteError("the word filter could not be changed")

    @_site_action
    def restore_filter(self, word_filter: str) -> None:
        """Put back the word filter that the user had before `word_filter`."""
        if self._user_filter in (None, word_filter):
            return
        logger.info("Putting back your own word filter on renshuu")
        if not self._open_kanji(FIRST_WORD[0], self._user_filter):
            raise SiteError("the page of the kanji did not open")

    @_site_action
    def read_words(self, kanji: str, word_filter: str, checkpoint) -> list | None:
        """Every word of every page of every reading, or None when renshuu has
        no page for this kanji. `checkpoint` is called between two pages."""
        logger.info("Opening the page of %s", kanji)
        if not self._open_kanji(kanji, word_filter):
            return None

        words = {}
        for tab in self._page.evaluate(LIST_TABS):
            logger.info("Moving to tab (reading): %s", tab["reading"])
            page, pages = 0, 1
            while page < pages:
                checkpoint()
                if page:
                    self._wait_turn()
                    self._run(OPEN_TAB_PAGE, [tab["id"], page], "misc/lookup_kanji")
                    self._page.wait_for_function(TAB_PAGE_IS_READY, arg=[tab["id"], page])
                content = self._page.evaluate(READ_TAB_PAGE, tab["id"])
                pages = content["pages"]
                for item in content["words"]:
                    if not item["written"]:
                        raise SiteError("a word could not be read: the site may have changed")
                    words[item["id"]] = Word(**item)
                page += 1
                logger.info("Page %d/%d read: %d words", page, pages, len(content["words"]))
        return list(words.values())

    # --- Lists ---

    def _open_add_window(self, word_id: str) -> None:
        self._wait_turn()
        self._page.evaluate(CLOSE_ADD_WINDOW)
        self._run(OPEN_ADD_WINDOW, word_id, "misc/load_add")
        self._page.wait_for_selector(f"#load_add_modal #mark_check_{word_id}", state="attached")

    @_site_action
    def word_lists(self) -> list:
        """The user's word lists, as shown in the window that adds a word."""
        logger.info("Reading your word lists")
        self._open_add_window(FIRST_WORD_ID)
        lists = [WordList(**item) for item in self._page.evaluate(READ_LISTS)]
        self._page.evaluate(CLOSE_ADD_WINDOW)
        return lists

    @_site_action
    def add_word(self, word_id: str, list_id: str, dry_run: bool = False) -> bool:
        """Add a word. Return False if it was already in the list. A checked
        box is never clicked, because this would remove the word."""
        self._open_add_window(word_id)
        box = self._page.locator(f"#load_add_modal #mark_ccheck_{list_id}")
        if not box.count():
            raise SiteError("the list is not in the window that adds words")
        missing = not box.is_checked()
        if missing and not dry_run:
            script = "id => document.querySelector(`#load_add_modal #mark_ccheck_${id}`).click()"
            self._run(script, list_id, "misc/ext_altersmark")
        self._page.evaluate(CLOSE_ADD_WINDOW)
        return missing

    def _choose_set(self, set_name: str) -> None:
        """In the form of a new list, choose a set, or ask for a new one."""
        page = self._page
        page.check("#groupdiv_check")
        for option in page.evaluate(READ_SETS):
            if option["value"] != NEW_SET and same_name(option["name"], set_name):
                logger.info("Choosing the set: %s", option["name"])
                page.select_option("#grouping", value=option["value"])
                return
        logger.info("Creating the set: %s", set_name)
        page.select_option("#grouping", value=NEW_SET)
        page.fill("#custom_form input[name=newgroup_title]", set_name)

    @_site_action
    def create_list(self, name: str, set_name: str, description: str) -> None:
        """Create a private list that contains one first word, in a set if
        `set_name` is not empty."""
        page = self._page
        logger.info("Creating the private list: %s", name)
        self._wait_turn()
        self._visit(HOME_PAGE + NEW_LIST_PAGE)
        page.fill("#custom_form input[name=title]", name)
        if set_name and not same_name(set_name, NO_SET):
            self._choose_set(set_name)
        page.fill("#custom_form textarea[name=description]", description)
        page.check("#lprivacy")
        logger.info("Adding its first word: %s", FIRST_WORD)
        page.fill("#search_terms", FIRST_WORD)
        self._wait_turn()
        page.click('#custom_form button[onclick^="customSearch"]')
        page.click(f"#add_{FIRST_WORD_ID}")
        self._wait_turn()
        logger.info("Saving the list")
        with page.expect_response(lambda r: "custom/list_edit_back" in r.url) as info:
            page.click("#finish_top")
        if not info.value.ok:
            raise SiteError(f"renshuu answered with error {info.value.status}")
        page.wait_for_timeout(2000)  # the site opens another page by itself
        self.go_home()
