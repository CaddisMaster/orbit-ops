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


# --- 02 Services that find each other (#525) ----------------------------------------------------
@pytest.mark.criterion(525, "Module 02 of Unit 2.4 is complete content")
def test_module_02_is_complete():
    module = _module("services-that-find-each-other")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("compose")[1] is module


@pytest.mark.criterion(525, "Unit 2.4 module 02's lab checks hold on any machine")
def test_module_02s_lab_checks_hold_on_any_machine():
    """The examples are a real run. A machine without IPv6, other host ports, an image that lists no
    port and CRLF pass. A scanner that's still published, a dash only on the internal network, a
    labels that reaches the scanner, and a hold that isn't internal don't."""
    module = _module("services-that-find-each-other")
    examples = [box.example for box in module.lab.boxes]
    before, after, page, refused = examples
    assert _passes(module, examples)
    other = [
        before.replace(", [::]:8766->80/tcp", "").replace("8766", "9766"),
        after.replace("hold 80/tcp", "hold ").replace("8088", "9088").replace("bay-hold_front,bay-hold_hold", "bay-hold_hold,bay-hold_front"),
        page.replace("\n", "\r\n"),
        refused.replace("\n", "\r\n"),
    ]
    assert _passes(module, other)

    def fails(box, text):
        pasted = list(examples)
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, after)  # taken after the change
    assert fails(1, before)  # nothing changed
    assert fails(1, after.replace("bay-hold_hold 80/tcp\n", "bay-hold_hold,bay-hold_default 127.0.0.1:8766->80/tcp\n"))  # still published
    assert fails(1, after.replace("scanner bay-hold_hold", "scanner bay-hold_hold,bay-hold_default"))  # it can call out
    assert fails(1, after.replace("labels bay-hold_front", "labels bay-hold_default"))  # no front list
    assert fails(1, after.replace("127.0.0.1:8088->80/tcp", "80/tcp"))  # dash only on hold
    assert fails(2, "wget: bad address 'scanner'\n")  # dash isn't on hold
    assert fails(3, page + "true\n")  # labels still reaches it
    assert fails(3, refused.replace("true", "false"))  # hold is an ordinary network


def test_module_02s_files_say_what_the_lesson_says():
    """The setup's project starts with no networks and the scanner on every address, the lesson's
    three services share networks as its prose says, and the page the checks look for is the setup's."""
    module = _module("services-that-find-each-other")
    text = (UNIT / "02-services-that-find-each-other.md").read_text()
    setup = yaml.safe_load(re.search(r"<<'END'\n(.*?)\nEND", module.lab.setup, re.S)[1])
    assert "networks" not in setup and setup["services"]["scanner"]["ports"] == ["8766:80"]
    assert "hold scanner: ready, run 33 on file" in module.lab.setup and "#" not in module.lab.setup
    lesson = next(y for y in map(yaml.safe_load, re.findall(r"```yaml\n(.*?)```", text, re.S)) if "printer" in y.get("services", {}))
    on = {name: set(service["networks"]) for name, service in lesson["services"].items()}
    assert on["web"] & on["gauge"] and on["web"] & on["printer"] and not on["gauge"] & on["printer"]
    assert set(lesson["networks"]) == set().union(*on.values())


# --- 03 Settings and data (#526) ----------------------------------------------------------------
@pytest.mark.criterion(526, "Module 03 of Unit 2.4 is complete content")
def test_module_03_is_complete():
    module = _module("settings-and-data")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("compose")[2] is module


@pytest.mark.criterion(526, "Unit 2.4 module 03's lab checks hold on any machine")
def test_module_03s_lab_checks_hold_on_any_machine():
    """The examples are a real run. Another message, Compose 2.40's double spaces, a terminal's final
    lines and CRLF pass. A record that never went, a Postgres that wasn't ready, no message, a
    volume mounted in the wrong place, an .env Git can see, and a plain `down` don't."""
    module = _module("settings-and-data")
    examples = [box.example for box in module.lab.boxes]
    lost, refused, kept, deleted = examples
    assert _passes(module, examples)
    terminal = (
        " ✔ Container bay-records-records-1  Removed   0.2s\n ✔ Volume bay-records_records-data    Removed   0.0s\n"
        " ✔ Network bay-records_default      Removed   0.1s\n" + lost
    )
    other = [lost.replace("\n", "\r\n"), refused.replace("put it in .env, never in this file", "no password"), kept.replace("\n", "\r\n"), terminal]
    assert _passes(module, other)

    def fails(box, text):
        pasted = list(examples)
        pasted[box] = text
        return not _passes(module, pasted)

    waiting = 'psql: error: connection to server on socket "/var/run/postgresql/.s.PGSQL.5432" failed: FATAL:  database "bay" does not exist\n'
    assert fails(0, kept)  # never taken down
    assert fails(0, waiting)  # not ready yet, which isn't a missing table
    assert fails(1, refused.split(" a value")[0] + " a value\n")  # ${NAME?}, with no message
    assert fails(1, 'level=warning msg="The \\"BAY_DB_PASSWORD\\" variable is not set. Defaulting to a blank string."\n')
    assert fails(2, lost + " M compose.yaml\n?? .gitignore\n")  # the volume is mounted somewhere else
    assert fails(2, kept.replace("?? .gitignore", "?? .env\n?? .gitignore"))  # Git can see the password
    assert fails(2, kept.replace("?? .gitignore", "A  .env\n?? .gitignore"))  # already added
    assert _passes(module, [lost, refused, kept.replace("?? .gitignore", "?? .env.example\n?? .gitignore"), deleted])  # as the lesson advises
    assert fails(3, " Container bay-records-records-1 Removed\n" + kept)  # down, without -v


def test_module_03s_files_say_what_the_lesson_says():
    """The night shift's file has its password in it and no volume, the quiz's broken file really
    leaves out the top-level volumes, and the lesson's declares every volume it mounts."""
    module = _module("settings-and-data")
    text = (UNIT / "03-settings-and-data.md").read_text()
    setup = yaml.safe_load(re.search(r"<<'END'\n(.*?)\nEND", module.lab.setup, re.S)[1])
    records = setup["services"]["records"]
    assert records["environment"]["POSTGRES_PASSWORD"] == "airlock-7" and "volumes" not in records
    assert "#" not in module.lab.setup
    broken = next(yaml.safe_load(q.code) for q in module.quiz if getattr(q, "lang", "") == "yaml")
    assert broken["services"]["stores"]["volumes"] == ["stores-data:/data"] and "volumes" not in broken
    lesson = [y for y in map(yaml.safe_load, re.findall(r"```yaml\n(.*?)```", text, re.S)) if "volumes" in y]
    assert lesson and all(set(y["volumes"]) == {"stores-data"} for y in lesson)
