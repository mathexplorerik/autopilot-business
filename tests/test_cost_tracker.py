"""
Cost tracker tests (V16)
A book is charged only for images made in this run. Pages reused by
resume, the manual provider, failed pages and pages without image
information cost nothing. One test goes through BookEngine.build() with
fake pages, so the real counting line is covered.
"""

import contextlib
import io
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.analytics.cost_tracker import CostTracker


def page(n, image="missing"):
    p = {"page": n, "positive": "a lion, page number " + str(n)}
    if image != "missing":
        p["image"] = image
    return p


def test_new_images_are_counted():
    pages = [page(1, {"success": True, "provider": "stability"}),
             page(2, {"success": True, "provider": "openai"})]
    assert CostTracker().count_new_images(pages) == 2, "real new images were not counted"
    print("[PASS] images made in this run are counted")


def test_reused_failed_manual_and_missing_are_not_counted():
    pages = [
        page(1, {"success": True, "provider": "stability", "skipped": True}),
        page(2, {"success": False, "provider": "stability"}),
        page(3, {"success": True, "provider": "manual"}),
        page(4),
        page(5, {"success": "yes", "provider": "stability"}),
        page(6, "not a dict"),
    ]
    assert CostTracker().count_new_images(pages) == 0, "something that cost nothing was counted"
    print("[PASS] reused, failed, manual, missing and malformed pages are not counted")


def test_garbage_input_never_crashes():
    for bad in (None, "text", 5, {}, [None], [1, "x", []]):
        assert CostTracker().count_new_images(bad) == 0, "garbage input was counted: " + repr(bad)
    print("[PASS] garbage input counts as zero and never crashes")


def test_cost_follows_the_count():
    tracker = CostTracker()
    assert tracker.calculate_book_cost("stability", 40, 2)["estimated_total_cost"] == 0.06, "2 stability images should cost 0.06"
    assert tracker.calculate_book_cost("stability", 40, 0)["estimated_total_cost"] == 0.0, "no new images should cost nothing"
    print("[PASS] the cost follows the number of new images")


def test_build_does_not_charge_for_reused_pages():
    from agents.engines.book_engine.book_engine import BookEngine

    pages = [
        page(1, {"success": True, "provider": "stability"}),
        page(2, {"success": True, "provider": "stability", "skipped": True}),
        page(3, {"success": False, "provider": "stability"}),
        page(4, {"success": True, "provider": "stability"}),
        page(5),
    ]
    engine = BookEngine()
    saved = {}

    def capture(title, data):
        saved.update(data)

    with mock.patch.object(engine.pipeline, "generate", return_value=pages), \
            mock.patch.object(engine.cost_tracker, "save_cost_record", capture), \
            contextlib.redirect_stdout(io.StringIO()):
        engine.build(keyword="lion", book_type="story", age_group="kids", provider="stability")

    assert saved.get("images_generated") == 2, (
        "build charged for " + str(saved.get("images_generated")) + " images, expected 2 (one reused, one failed, one without image info)"
    )
    print("[PASS] BookEngine.build charges only for the 2 new images, not for the reused or failed pages")


def run_all():
    tests = [
        test_new_images_are_counted,
        test_reused_failed_manual_and_missing_are_not_counted,
        test_garbage_input_never_crashes,
        test_cost_follows_the_count,
        test_build_does_not_charge_for_reused_pages,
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
        print(str(failed) + "/" + str(len(tests)) + " cost tracker tests FAILED")
    else:
        print("All " + str(len(tests)) + " cost tracker tests PASSED")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if run_all() else 1)
