"""
Parser pages rule test (V16)
The command parser and master.py must agree on when --pages is honoured:
only for story books of 10-60 pages. These tests check the parser's
warnings, and that its range is the same one master.py uses.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import master
from agents.command_parser import CommandParser


def parse(text):
    return CommandParser().parse(text)


def has(items, fragment):
    return any(fragment in item for item in items)


def test_story_pages_inside_the_range_are_used_not_warned():
    for pages in (10, 20, 50, 60):
        r = parse(str(pages) + " page lion story book")
        assert not has(r["warnings"], "ignored"), str(pages) + " story pages got an ignored warning"
        assert has(r["notes"], "pages=" + str(pages) + " is used"), str(pages) + " story pages have no 'is used' note"
    print("[PASS] story books of 10-60 pages are told their pages are used")


def test_other_cases_are_warned_as_ignored():
    for text in ("50 page lion book", "9 page lion story book", "61 page lion story book", "99 page lion story book"):
        r = parse(text)
        assert has(r["warnings"], "will be ignored"), text + " was not warned"
        assert not has(r["notes"], "is used"), text + " was wrongly told its pages are used"
    print("[PASS] non-story books and pages outside 10-60 are warned as ignored")


def test_parser_range_matches_the_range_master_py_uses():
    cmd = master.MasterCommand()
    lo, hi = CommandParser.PAGES_HONOURED_MIN, CommandParser.PAGES_HONOURED_MAX
    story = {"book_type": "story"}
    for pages in range(lo - 3, hi + 4):
        honoured = cmd._pages_for_build({"pages": pages, "book_type": "story"}) is not None
        assert honoured == (lo <= pages <= hi), (
            "master.py and the parser disagree at " + str(pages) + " pages (parser range " + str(lo) + "-" + str(hi) + ")"
        )
    assert cmd._pages_for_build({"pages": 20, "book_type": "coloring_books"}) is None, "master.py honours pages for a non-story book"
    print("[PASS] the parser's 10-60 range matches the range master.py really uses")


def run_all():
    tests = [
        test_story_pages_inside_the_range_are_used_not_warned,
        test_other_cases_are_warned_as_ignored,
        test_parser_range_matches_the_range_master_py_uses,
    ]
    failed = 0
    for test in tests:
        try:
            test()
        except AssertionError as e:
            failed += 1
            print("[FAIL] " + test.__name__ + ": " + str(e))
        except Exception as e:
            failed += 1
            print("[ERROR] " + test.__name__ + ": " + type(e).__name__ + ": " + str(e))
    print()
    if failed:
        print(str(failed) + "/" + str(len(tests)) + " parser pages rule tests FAILED")
    else:
        print("All " + str(len(tests)) + " parser pages rule tests PASSED")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if run_all() else 1)
