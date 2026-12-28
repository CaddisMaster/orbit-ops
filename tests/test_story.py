"""The Life Support mystery (#84) is planned in docs/story.md before it's threaded:
the cause, and for each clue the unit, the module and the command that finds it."""

import re
from pathlib import Path

import pytest

from tests.conftest import real_catalog

STORY = (Path(__file__).resolve().parents[1] / "docs" / "story.md").read_text()


def _clues() -> list[dict[str, str]]:
    table = STORY.split("## The clues, unit by unit", 1)[1]
    rows = [r for r in table.splitlines() if r.startswith("| ") and not r.startswith("| Unit") and "---" not in r]
    keys = ["unit", "module", "clue", "finds", "status"]
    return [dict(zip(keys, (c.strip() for c in re.split(r"(?<!\\)\|", r)[1:-1]), strict=True)) for r in rows]


@pytest.mark.criterion(84, "The mystery is written down before it's threaded")
def test_story_md_names_the_cause_and_every_clue():
    assert "## What happened" in STORY and "/etc/cron.d/scrubber-maint" in STORY
    clues = _clues()
    life_support = [c["unit"].split()[0] for c in clues if c["unit"].startswith("1.")]
    assert life_support == ["1.1", "1.1", "1.2", "1.3", "1.4", "1.5"]
    assert [c["unit"].split()[0] for c in clues if c["unit"].startswith("2.")] == ["2.1", "2.1", "2.1", "2.2", "2.2", "2.3", "2.4"]
    for clue in clues:
        assert clue["module"] and clue["clue"], clue
        assert "`" in clue["finds"], f"{clue['unit']}: name the command that finds it"


def test_the_written_clues_name_real_modules():
    catalog = real_catalog()
    titles = {m.title for m in catalog.ordered_modules()}
    for clue in _clues():
        if clue["status"].startswith("written"):
            assert clue["module"].split(" ", 1)[1] in titles, clue["module"]


def test_the_stories_times_agree_with_the_content():
    catalog = real_catalog()
    assert "02:40 scrubber B: offline" in str(catalog.modules["the-filesystem"].terminal.files)
    assert "35 2 * * *" in str(catalog.modules["scheduling-with-cron"].terminal.files)
    assert "02:35" in STORY and "02:40" in STORY


@pytest.mark.criterion(160, "The story file agrees")
def test_unit_13s_clue_is_marked_written():
    git = next(c for c in _clues() if c["unit"].startswith("1.3"))
    assert git["status"].startswith("written") and git["module"] == "03 Reading history"
    assert "git log -S scrubber-flush" in git["finds"] and "git show" in git["finds"]


@pytest.mark.criterion(446, "Unit 2.2's clues are planned before its modules are written")
def test_unit_22s_clues_are_planned_and_leave_45_open():
    docker = [c for c in _clues() if c["unit"].startswith("2.2")]
    assert [c["module"] for c in docker] == ["02 Images, tags and digests", "10 Capstone: ship the scanner"]
    assert "2026-09-30" in docker[0]["clue"] and "depot-sync" in docker[1]["clue"]
    assert "docker image inspect" in docker[0]["finds"] and "docker history" in docker[1]["finds"]
    # The thread stays open: what's in the crate and the image, and who sent FLUSH, is Unit 4.5's.
    cargo = STORY.split("# Cargo & Fabrication", 1)[1]
    assert "Unit 4.5" in cargo and "stays sealed" in docker[1]["clue"]


@pytest.mark.criterion(502, "Unit 2.3's clue is planned before its modules are written")
def test_unit_23s_clue_is_planned_and_leaves_45_open():
    hardening = [c for c in _clues() if c["unit"].startswith("2.3")]
    assert [c["module"] for c in hardening] == ["03 Not as root"]
    clue = hardening[0]
    assert "`fab`" in clue["clue"] and "root" in clue["clue"] and "stays sealed" in clue["clue"]
    assert "{{.Config.User}}" in clue["finds"]
    cargo = STORY.split("# Cargo & Fabrication", 1)[1]
    assert "Unit 4.5" in cargo and "pinning by digest is the answer" in cargo
