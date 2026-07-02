import pytest

from riffmaster.services.srs import MIN_EASE, ReviewItem, rate


def test_first_success_schedules_one_day():
    item = rate(ReviewItem(), rating=2)
    assert item.interval_days == 1.0
    assert item.reps == 1


def test_second_success_schedules_three_days():
    item = rate(rate(ReviewItem(), 2), 2)
    assert item.interval_days == 3.0
    assert item.reps == 2


def test_intervals_grow_with_ease_after_warmup():
    item = ReviewItem()
    for _ in range(3):
        item = rate(item, 2)
    assert item.interval_days == pytest.approx(3.0 * 2.5)


def test_fail_resets_and_counts_lapse():
    item = rate(rate(ReviewItem(), 2), 0)
    assert item.interval_days == 0.0
    assert item.reps == 0
    assert item.lapses == 1
    assert item.ease == 2.2


def test_ease_never_below_floor():
    item = ReviewItem(ease=1.3)
    item = rate(item, 0)
    assert item.ease == MIN_EASE


def test_hard_rating_grows_interval_slowly():
    item = ReviewItem(ease=2.5, interval_days=10.0, reps=5)
    updated = rate(item, 1)
    assert updated.interval_days == pytest.approx(12.0)
    assert updated.ease == pytest.approx(2.35)


def test_invalid_rating_raises():
    with pytest.raises(ValueError):
        rate(ReviewItem(), 5)
