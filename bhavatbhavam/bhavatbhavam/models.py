from dataclasses import dataclass, field

PLANETS: list[str] = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
NODES: list[str] = ["Ra", "Ke"]

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
RASHI_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sgr", "Cap", "Aqu", "Pis"]


@dataclass
class Chart:
    lagna_rashi: int
    planets: dict[str, int]
    nodes: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        missing = set(PLANETS) - set(self.planets)
        if missing:
            raise ValueError(f"Chart is missing required planet(s): {', '.join(sorted(missing))}")

    def house_of_rashi(self, rashi: int) -> int:
        """House number (1-12) counted from lagna_rashi. House 1 = lagna_rashi's sign."""
        return (rashi - self.lagna_rashi) % 12 + 1

    def rashi_of_house(self, house: int) -> int:
        """Inverse of house_of_rashi: which sign occupies a given house number."""
        return (self.lagna_rashi - 1 + house - 1) % 12 + 1
