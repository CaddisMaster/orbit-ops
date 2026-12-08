"""The room comes back online (#469): app/scenery.py is a pure function of the catalog and
the completed modules; the page stacks what it returns on the room; the art draws every name.

What only a browser shows (the stages lid open and lid shut, the shuttle docking at the
freighter's stern) was checked with Playwright and is in the PR body."""

import re
from datetime import UTC, datetime
from pathlib import Path
from typing import get_args

import pytest

from app.content.schema import Scenery as SceneryName
from app.db import SessionLocal
from app.models import ModuleProgress
from app.scenery import LAYERS, LIGHTS, LIT, Scenery, scenery
from art import room
from tests.conftest import real_catalog

CSS = (Path(__file__).resolve().parents[1] / "app" / "static" / "css" / "style.css").read_text()
CORE = ["linux-shell", "bash-scripting", "git", "networking", "systemd"]


def _modules(*units: str) -> set[str]:
    catalog = real_catalog()
    return {m for u in units for m in catalog.units[u].modules}


# --- the pure function, a stage at a time -----------------------------------------------------
@pytest.mark.criterion(469, "Scenery is derived, not stored")
def test_nothing_complete_is_the_dark_room():
    assert scenery(real_catalog(), set()) == Scenery(0, ())


@pytest.mark.criterion(469, "Scenery is derived, not stored")
@pytest.mark.parametrize("done", range(1, len(CORE) + 1))
def test_each_life_support_unit_raises_the_light_a_step(done):
    stage = scenery(real_catalog(), _modules(*CORE[:done]))
    assert stage.light == done
    assert stage.layers == tuple(n for n in LAYERS if n in LIGHTS[:done])


def test_the_light_counts_units_in_any_order():
    stage = scenery(real_catalog(), _modules("linux-shell", "systemd"))
    assert stage == Scenery(2, ("lamp",))  # systemd's "overheads" is a step with no layer


def test_a_half_finished_unit_changes_nothing():
    some = set(real_catalog().units["bash-scripting"].modules[:-1])
    assert scenery(real_catalog(), _modules("linux-shell") | some) == Scenery(1, ("lamp",))


@pytest.mark.criterion(469, "Scenery is derived, not stored")
@pytest.mark.parametrize(
    ("units", "added"),
    [
        (["python-ops"], ("arm-lights",)),
        (["python-ops", "docker"], ("arm-lights", "freighter")),
    ],
)
def test_cargo_and_fabrication_add_to_the_window(units, added):
    stage = scenery(real_catalog(), _modules(*CORE, *units))
    assert stage.light == room.FULL
    assert stage.layers == tuple(n for n in LAYERS if n in LIGHTS) + added


def test_units_with_no_modules_yet_are_never_complete():
    catalog = real_catalog()
    for name in ("cargo", "tugs"):  # Dockerfile hardening and Compose aren't written yet
        unit = next(u for u in catalog.units.values() if u.scenery == name)
        if not unit.modules:
            assert name not in scenery(catalog, set(catalog.modules)).layers


@pytest.mark.criterion(498, "Every Fleet Command unit changes the room")
def test_every_fleet_command_unit_names_a_layer_the_art_draws():
    catalog = real_catalog()
    track = next(t for t in catalog.tracks if t.slug == "kubernetes")
    names = [catalog.units[slug].scenery for slug in track.units]
    assert names == ["supply-ships", "depot", "gate", "flagship", "fleet"]
    assert all(n in room.LAYERS for n in names)


def test_classes_carry_the_light_and_the_freighter():
    assert Scenery(0, ()).classes == "light-0"
    assert Scenery(5, ("lamp", "freighter")).classes == "light-5 has-freighter"


# --- the page ---------------------------------------------------------------------------------
def _complete(user, *units: str) -> None:
    with SessionLocal() as db:
        for slug in _modules(*units):
            db.add(ModuleProgress(user_id=user.id, module_slug=slug, status="complete", score=100, completed_at=datetime.now(UTC)))
        db.commit()


def _layers(page: str) -> list[str]:
    return re.findall(r'<div class="scenery scenery--([a-z-]+)"></div>', page)


@pytest.mark.criterion(469, "A new learner sees the starting room")
@pytest.mark.parametrize("path", ["/", "/syllabus", "/map", "/badges", "/modules/the-filesystem"])
def test_a_new_learner_sees_the_dark_room(logged_in, path):
    page = logged_in.get(path).text
    assert re.search(r'<body class="[^"]*\blight-0"', page)
    assert _layers(page) == []


@pytest.mark.criterion(469, "The room reflects completed decks")
@pytest.mark.parametrize("path", ["/", "/syllabus", "/modules/what-a-container-is"])
def test_a_finished_deck_shows_its_scenery_and_every_earlier_stage(logged_in, user, path):
    _complete(user, *CORE, "python-ops", "docker")
    page = logged_in.get(path).text
    assert re.search(r'<body class="[^"]*\blight-5 has-freighter"', page)
    assert _layers(page) == ["lamp", "wall-lights", "status-strip", "comms-lights", "arm-lights", "freighter"]


def test_the_room_is_the_learners_own(logged_in, make_user):
    _complete(make_user(), *CORE)
    assert re.search(r'<body class="[^"]*\blight-0"', logged_in.get("/").text)


def test_a_page_with_no_learner_shows_the_room_lit(client):
    page = client.get("/login").text
    assert re.search(r'<body class="[^"]*\blight-5"', page)
    assert _layers(page) == list(LIT.layers) == ["lamp", "wall-lights", "status-strip", "comms-lights"]


# --- names, art and CSS agree -----------------------------------------------------------------
def test_every_scenery_name_is_a_light_or_a_layer():
    names = set(get_args(SceneryName))
    assert names == set(LIGHTS) | set(LAYERS)
    assert len(LIGHTS) == room.FULL == len(room.LIGHT) - 1


def test_every_layer_and_light_step_has_its_css():
    for name in LAYERS:
        assert f'.scenery--{name} {{ background-image: url("../img/scenery-{name}.png"); }}' in CSS
    for n in range(room.FULL):
        for selector, image in [
            (f"body.light-{n}::before", f"room-wide-light-{n}"),
            (f".light-{n} .room", f"room-light-{n}"),
            (f".light-{n} .laptop-deck", f"laptop-deck-light-{n}"),
            (f".light-{n} .lid", f"laptop-lid-light-{n}"),
            (f".light-{n} .laptop-shut", f"laptop-closed-light-{n}"),
        ]:
            assert f'{selector} {{ background-image: url("../img/{image}.png"); }}' in CSS


@pytest.mark.criterion(469, "Scenery respects reduced motion")
def test_no_scenery_layer_animates():
    rules = re.findall(r"^\.scenery[^{]*\{[^}]*\}", CSS, re.M)
    assert len(rules) == len(LAYERS) + 1
    assert not any("animation" in r or "transition" in r for r in rules)


def test_the_shuttle_docks_at_the_freighters_stern():
    left = f"{room.FREIGHTER_STERN / room.W * 100:.3f}%"
    assert f".has-freighter .window-event.shuttle-dock img {{ left: {left}; animation-name: shuttle-dock-stern; }}" in CSS
    reduced = CSS[CSS.index("@media (prefers-reduced-motion: reduce) {\n  /* Every event"):]
    assert ".has-freighter .window-event.shuttle-dock img { animation: none; }" in reduced


def test_the_window_is_never_dimmed():
    dark, lit = room.render(0), room.render(room.FULL)
    x0, y0, x1, y1 = room.WINDOW
    for y in range(y0, y1 + 1, 7):
        for x in range(x0, x1 + 1, 7):
            assert dark.rows[y][x] == lit.rows[y][x]
