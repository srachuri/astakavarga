from dataclasses import dataclass, field


@dataclass
class House:
    number: int
    rashi: int
    planets: list[str] = field(default_factory=list)


@dataclass
class D1Chart:
    houses: list[House]

    def planet_rashi(self, planet: str) -> int:
        for house in self.houses:
            if planet in house.planets:
                return house.rashi
        raise ValueError(f"Planet {planet!r} not placed in chart")


def build_chart(planet_houses: dict[str, int]) -> D1Chart:
    """
    Kalapurusha-fixed houses: House 1 is always Aries (rashi 1), House 2 is
    always Taurus (rashi 2), ... House 12 is always Pisces (rashi 12),
    regardless of the actual ascendant. "As" (the Ascendant) is placed like
    any other point, via planet_houses.
    """
    houses = [House(number=n, rashi=n, planets=[]) for n in range(1, 13)]
    for planet, house_number in planet_houses.items():
        houses[house_number - 1].planets.append(planet)
    return D1Chart(houses=houses)


PLANETS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"]

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
RASHI_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sgr", "Cap", "Aqu", "Pis"]
