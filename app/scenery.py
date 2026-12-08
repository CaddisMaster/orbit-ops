"""What the room behind the laptop shows (#469): a pure function of the catalog and the
learner's completed modules, like the station map. Nothing is stored.

Each unit may name its `scenery` in syllabus.yml. The station starts dark, on emergency
lighting, and each completed unit with one of LIGHTS brings the room's light up a step, in
whatever order they're done; the last turns the emergency lights off. Every other name is a
layer the unit adds, drawn by art/room.py and stacked on the room in style.css.
"""

from dataclasses import dataclass

from app.content import Catalog
from app.progress import unit_complete
from art import room

# Life Support's units: each raises the light a step. "overheads" adds no layer of its own.
LIGHTS = ("lamp", "wall-lights", "status-strip", "comms-lights", "overheads")
# Every layer, bottom to top: the order they stack in.
LAYERS = tuple(room.LAYERS)


@dataclass(frozen=True)
class Scenery:
    light: int = room.FULL  # 0 (emergency lighting) to room.FULL
    layers: tuple[str, ...] = ()  # in LAYERS order

    @property
    def classes(self) -> str:
        """The body's classes: the light step, and what other art must make room for."""
        names = [f"light-{self.light}"]
        if "freighter" in self.layers:
            names.append("has-freighter")  # the shuttle docks at its stern instead (style.css)
        return " ".join(names)


# A page with no learner (sign-in, errors): the room fully lit.
LIT = Scenery(room.FULL, tuple(n for n in LAYERS if n in LIGHTS))


def scenery(catalog: Catalog, completed: set[str]) -> Scenery:
    done = {
        unit.scenery
        for unit in catalog.units.values()
        if unit.scenery and unit_complete(catalog, unit.slug, completed)
    }
    light = min(room.FULL, len(done & set(LIGHTS)))
    return Scenery(light, tuple(n for n in LAYERS if n in done))
