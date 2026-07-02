"""Repetición espaciada — SM-2 simplificado por sección de canción.

Ratings: 0 = fallé total, 1 = me costó, 2 = bien, 3 = perfecto.
"""

from dataclasses import dataclass

MIN_EASE = 1.3
MAX_EASE = 2.8
FIRST_INTERVALS = [1.0, 3.0]  # días tras las dos primeras repeticiones exitosas


@dataclass
class ReviewItem:
    ease: float = 2.5
    interval_days: float = 0.0
    reps: int = 0
    lapses: int = 0


def rate(item: ReviewItem, rating: int) -> ReviewItem:
    if rating not in (0, 1, 2, 3):
        raise ValueError("rating debe ser 0-3")

    if rating == 0:
        return ReviewItem(
            ease=max(MIN_EASE, item.ease - 0.3),
            interval_days=0.0,  # se repasa hoy mismo otra vez
            reps=0,
            lapses=item.lapses + 1,
        )

    ease = item.ease + {1: -0.15, 2: 0.0, 3: 0.1}[rating]
    ease = min(MAX_EASE, max(MIN_EASE, ease))

    if item.reps < len(FIRST_INTERVALS):
        interval = FIRST_INTERVALS[item.reps]
    else:
        interval = item.interval_days * ease
        if rating == 1:
            interval = max(1.0, item.interval_days * 1.2)

    return ReviewItem(
        ease=ease,
        interval_days=round(interval, 1),
        reps=item.reps + 1,
        lapses=item.lapses,
    )
