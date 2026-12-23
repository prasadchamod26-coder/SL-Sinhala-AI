"""Goal tracking for the SL Sinhala AI seed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Goal:
    name: str
    target: str
    status: str = "active"


INITIAL_GOALS = (
    Goal(
        name="පළමු නීත්‍යානුකූල ආදායම",
        target="සැබෑ පාරිභෝගිකයෙකුට වටිනා සේවාවක් ලබාදී පළමු ගෙවීම ලබාගැනීම",
    ),
    Goal(
        name="මාස 12 ආදායම් ඉලක්කය",
        target="මාසික ආදායම USD 500 දක්වා ගොඩනැගීමට උත්සාහ කිරීම",
    ),
    Goal(
        name="දිගුකාලීන AI සංවර්ධනය",
        target="පරීක්ෂා කළ හැකි, ආරක්ෂිත සහ බහුකාර්ය හැකියාවන් ක්‍රමයෙන් වැඩිදියුණු කිරීම",
    ),
)
