"""Clocks, dates and months of the first GPU test. Nothing here reads a file."""
import datetime as dt
import os

SEED = 271224
MONTHS = "2023-09 2023-10 2023-11 2023-12 2024-01 2024-02 2024-05 2024-06 2024-09 2024-10".split()     # step 1's ten
FIT = tuple(MONTHS[:6])
SEALED = ("2024-03", "2024-04")
WINDOW = (43200, 79200)                              # requests kept in the Friday files: 12:00 to 22:00
START, LO, TARGET, HI = 57600, 61200, 68400, 75600   # replay from 16:00, score from 17:00, target 19:00, score until 21:00
END = 77400                                          # last request replayed in the recorded evening, 21:30
STOP = HI + 600                                      # rollouts end here: the last scored request has been served or missed
DECISIONS = tuple(range(LO, TARGET, 600))            # 17:00, 17:10, ... 18:50
SHARES = (0, 25, 50, 100)                            # percent of the suggested flow
FUTURES, BEATS, TEST_DATES = 64, 48, 6               # 48 is 75% of 64
CHECK_AT, CHECK_FUTURES = 64800, 8                   # exact check at 18:00
LIMIT = 1.0                                          # seconds per request: above this the study stops
FLEET = 7000
INVENTED = bool(os.environ.get("STEER_CITY"))        # the test town, never the real city
if INVENTED and os.environ.get("STEER_SMALL"):       # a short rehearsal: 2 dates, 16 futures
    TEST_DATES, FUTURES, BEATS = 2, 16, 12
elif len(DECISIONS) != 12 or TEST_DATES * len(DECISIONS) * FUTURES * len(SHARES) != 18432:
    raise ValueError("the first GPU test is 18,432 rollouts")


def allowed(month):
    """Refuse the sealed months by name, then anything outside the fit months."""
    month = str(month)[:7]
    if month in SEALED:
        raise PermissionError(f"{month} is sealed and must never be opened")
    if month not in FIT:
        raise PermissionError(f"{month} is not a fit month, so it is closed in this test")
    return month


def study(d):
    """build.study with only the weekday changed: Fridays, leaving out 21 to 23 November, 19 December to 8 January and Juneteenth."""
    return (d.weekday() == 4 and not dt.date(2023, 11, 21) <= d <= dt.date(2023, 11, 23)
            and not dt.date(2023, 12, 19) <= d <= dt.date(2024, 1, 8) and d != dt.date(2024, 6, 19))


def fridays(month):
    y, m = map(int, allowed(month).split("-"))
    return [str(d) for i in range(31) if (d := dt.date(y, m, 1) + dt.timedelta(i)).month == m and study(d)]


CALENDAR = sum((fridays(m) for m in FIT), [])
TESTS = CALENDAR[:TEST_DATES]


def key(date):
    """The number that seeds a date's draws, as in city2.Evening."""
    return (dt.date.fromisoformat(date) - dt.date(2024, 1, 1)).days + 1000
