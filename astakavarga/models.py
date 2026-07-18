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


def build_chart(lagna_rashi: int, planet_houses: dict[str, int]) -> D1Chart:
    houses = [
        House(number=n, rashi=((lagna_rashi - 1 + n - 1) % 12) + 1, planets=[])
        for n in range(1, 13)
    ]
    for planet, house_number in planet_houses.items():
        houses[house_number - 1].planets.append(planet)
    return D1Chart(houses=houses)


PLANETS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"]
