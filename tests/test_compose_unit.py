"""Unit 2.4, Docker Compose: what each module has to hold, beyond the rules every module meets.
Every module is a lab, like Units 2.2 and 2.3's: the learner pastes what their own Docker printed,
and these tests hold the checks to what any engine and any Compose v2 or later prints."""

import re
from pathlib import Path

import pytest
import yaml

from app import lab
from tests.conftest import real_catalog

UNIT = Path(__file__).resolve().parent.parent / "content/containers/compose"


def _module(slug):
    return real_catalog().modules[slug]


def _is_complete_lab(module):
    assert module.body_html
    assert module.lab and not module.challenge and not module.terminal
    assert any(q.type == "choice" and q.code for q in module.quiz), "a scenario question"
    assert len(module.cards) >= 3  # the loader refuses a card whose section isn't a heading
    for beat in ("open", "lab_done", "complete"):
        assert getattr(module.comms, beat), beat


def _passes(module, pasted):
    return lab.grade(module.lab, pasted).passed


def test_the_unit_opens_after_dockerfile_hardening():
    """Its capstone uses Unit 2.3's hardening, which needs Docker fundamentals itself."""
    units = real_catalog().units
    assert tuple(units["compose"].prerequisites) == ("dockerfile-hardening",)
    assert "docker" in units["dockerfile-hardening"].prerequisites


# --- 01 One file for the bay (#524) -------------------------------------------------------------
@pytest.mark.criterion(524, "Module 01 of Unit 2.4 is complete content")
def test_module_01_is_complete():
    module = _module("one-file-for-the-bay")
    _is_complete_lab(module)
    assert module.unit == "compose" and real_catalog().unit_modules("compose")[0] is module


@pytest.mark.criterion(524, "Unit 2.4 module 01's lab checks hold on any machine")
def test_module_01s_lab_checks_hold_on_any_machine():
    """The examples are a real run in a terminal on Compose 5.8. Piped output, Compose 2.40's double
    spaces, another host port and CRLF pass. A dashboard on every address, the wrong roll, everything
    recreated, nothing recreated, and `stop` in place of `down` don't."""
    module = _module("one-file-for-the-bay")
    examples = [box.example for box in module.lab.boxes]
    ps, logs, up, down = examples
    assert _passes(module, examples)

    piped_up = (
        " Container bay-deck-dash-1  Running\n Container bay-deck-labels-1  Recreate\n"
        " Container bay-deck-labels-1  Recreated\n Container bay-deck-labels-1  Starting\n Container bay-deck-labels-1  Started\n"
    )
    piped_down = "".join(
        f" {what}  {state}\n"
        for what in ("Container bay-deck-labels-1", "Container bay-deck-dash-1", "Network bay-deck_default")
        for state in ("Removing", "Removed")
    )
    assert _passes(module, [ps.replace("8088", "9000").replace("\n", "\r\n"), logs.replace("\n", "\r\n"), piped_up, piped_down])

    def fails(box, text):
        pasted = list(examples)
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, ps.replace("127.0.0.1:8088->80/tcp", "0.0.0.0:8088->80/tcp, [::]:8088->80/tcp"))
    assert fails(0, ps.splitlines()[0])  # labels never written
    assert fails(1, logs.replace("roll 7", "roll"))  # ROLL not set
    assert fails(2, up.replace("Running", "Started"))  # taken down first, so both are new
    assert fails(2, up.replace("Started", "Running"))  # the file wasn't saved
    assert fails(3, down.replace("Removed", "Stopped"))  # stop, not down


def test_module_01s_quoted_files_are_yaml_that_says_what_the_lesson_says():
    """The lesson's compose.yaml parses to the two services its table describes, the quiz's broken
    one really puts `image` beside `beacon`, and a pasted setup has no comments (#429)."""
    module = _module("one-file-for-the-bay")
    text = (UNIT / "01-one-file-for-the-bay.md").read_text()
    lesson = yaml.safe_load(re.search(r"```yaml\n(.*?)```", text, re.S)[1])
    assert lesson["services"] == {
        "relay": {"build": "./relay", "ports": ["127.0.0.1:9100:8000"]},
        "gauge": {"image": "alpine:3.24", "command": ["sleep", "600"], "environment": {"UNITS": "kPa"}},
    }
    broken = next(q.code for q in module.quiz if getattr(q, "lang", "") == "yaml")
    assert set(yaml.safe_load(broken)["services"]) == {"beacon", "image"}
    assert "#" not in module.lab.setup
