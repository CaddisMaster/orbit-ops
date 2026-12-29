"""Unit 2.4, Docker Compose: what each module has to hold, beyond the rules every module meets.
Every module is a lab, like Units 2.2 and 2.3's: the learner pastes what their own Docker printed,
and these tests hold the checks to what any engine and any Compose v2 or later prints."""

import base64
import io
import re
import tarfile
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


# --- 04 Ready, not just started (#527) ----------------------------------------------------------
@pytest.mark.criterion(527, "Module 04 of Unit 2.4 is complete content")
def test_module_04_is_complete():
    module = _module("ready-not-just-started")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("compose")[3] is module


@pytest.mark.criterion(527, "Unit 2.4 module 04's lab checks hold on any machine")
def test_module_04s_lab_checks_hold_on_any_machine():
    """The examples are a real run. A terminal's final lines, Compose 2.40's double spaces, other
    times and CRLF pass, and so does a `run` that prints no progress. A file that was already fixed, a healthcheck that asks over
    the socket, a restart policy in place of an order, `always`, and `exec` for `run` don't."""
    module = _module("ready-not-just-started")
    examples = [box.example for box in module.lab.boxes]
    cold, up, ready, once = examples
    assert _passes(module, examples)
    terminal = (
        " ✔ Volume bay-start_records-data  Created   0.0s\n ✔ Container bay-start-records-1  Healthy   10.7s\n ✔ Container bay-start-tables-1   Exited    11.2s\n"
        " ✔ Container bay-start-scanner-1  Started   11.3s\n"
    )
    later = re.sub(r"Up (?:Less than a second|\d+ seconds)", "Up About a minute", ready)
    assert _passes(module, [cold.replace("\n", "\r\n"), terminal, later, once[once.index("  id") :].replace("\n", "\r\n")])

    def fails(box, text):
        pasted = list(examples)
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, ready)  # the file was already fixed
    too_soon = up.replace("tables-1 Exited", 'tables-1 Error service "tables" didn\'t complete successfully: exit 2')
    assert too_soon != up and fails(1, too_soon)  # pg_isready with no -h: the temporary server said yes
    assert fails(1, up.replace("records-1 Healthy", "records-1 Started"))  # the short depends_on
    crashed = ready.replace("scanner-1  | scanner: ready", "scanner-1  | scanner: no records, giving up\nscanner-1  | scanner: ready")
    assert crashed != ready and fails(2, crashed)  # restarted until it worked
    assert fails(2, ready.replace("unless-stopped", "always")) and fails(2, ready.replace("unless-stopped", "no"))
    assert fails(2, ready.replace(" (healthy)", ""))
    policies = "/bay-start-records-1 unless-stopped"
    assert policies in ready and fails(2, ready.replace(policies, "/bay-start-records-1 no"))  # only the scanner
    assert fails(1, up.replace("records-data Created", "records-data Running"))  # not a cold start
    assert fails(3, once + "scanner Up 2 minutes\n")  # exec, or run with the project still up


def test_module_04s_files_say_what_the_lesson_says():
    """The bay's file gives no order, health or restart policy, which is the problem. Every condition
    in the lesson's files is real, and each service waited on for health has a healthcheck."""
    module = _module("ready-not-just-started")
    text = (UNIT / "04-ready-not-just-started.md").read_text()
    bay = yaml.safe_load(re.search(r"cat > compose\.yaml <<'END'\n(.*?)\nEND", module.lab.setup, re.S)[1])
    assert set(bay["services"]) == {"records", "tables", "scanner"} and "#" not in module.lab.setup
    assert not any({"depends_on", "healthcheck", "restart"} & set(s) for s in bay["services"].values())
    assert "IF NOT EXISTS" in module.lab.setup and "ON CONFLICT DO NOTHING" in module.lab.setup  # a job safe to repeat
    try_it = yaml.safe_load(re.search(r"cat > compose\.yaml <<'END'\n(.*?)\nEND", text.split("## Try it")[1], re.S)[1])["services"]
    conditions = {"service_started", "service_healthy", "service_completed_successfully"}
    for service in try_it.values():
        for name, wait in service.get("depends_on", {}).items():
            assert wait["condition"] in conditions
            assert wait["condition"] != "service_healthy" or "healthcheck" in try_it[name]


# --- 05 More than one file (#528) ---------------------------------------------------------------
@pytest.mark.criterion(528, "Module 05 of Unit 2.4 is complete content")
def test_module_05_is_complete():
    module = _module("more-than-one-file")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("compose")[4] is module


@pytest.mark.criterion(528, "Unit 2.4 module 05's lab checks hold on any machine")
def test_module_05s_lab_checks_hold_on_any_machine():
    """The examples are a real run. Other ports, the 09-30 date unquoted, a `run` that prints no
    progress and CRLF pass. The two `config`s swapped, a file still in place, a list replaced, a
    changed setting that lost the others, no profile, and a port on every address don't."""
    module = _module("more-than-one-file")
    examples = [box.example for box in module.lab.boxes]
    alone, merged, own, ran = examples
    assert _passes(module, examples)
    other = [
        alone.replace("8088", "9088").replace("\n", "\r\n"),
        merged.replace('"2026-09-30"', "2026-09-30").replace("\n", "\r\n"),
        own.replace("8089", "9089").replace("\n", "\r\n"),
        re.sub(r"(?m)^ Container .*\n", "", ran),
    ]
    assert _passes(module, other)
    probe = "    image: alpine:3.24\n"
    extra = own.replace(probe, probe + "    init: true\n    labels:\n      purpose: check\n")
    assert extra != own and _passes(module, [alone, merged, extra, ran])

    def fails(box, text):
        pasted = list(examples)
        assert text != pasted[box]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, merged) and fails(1, alone)
    assert fails(2, own.replace("      floor: null\n  probe", "      floor: null\n      uplink: null\n  probe"))  # still loaded
    second = own.index("      - mode: ingress", own.index("published"))
    assert fails(2, own[:second] + own[own.index("  fabricator:") :])  # !override, or the first port edited
    assert fails(2, own.replace('      BAY: "3"\n', ""))
    assert fails(2, own[: own.index("  probe:")] + own[own.index("networks:\n  floor:\n    name") :])  # no --profile
    assert fails(2, own.replace("127.0.0.1", "0.0.0.0", 1))
    assert fails(2, own.replace("        host_ip: 127.0.0.1\n", "", 1))  # "8089:80": Compose prints no host_ip
    assert fails(2, own.replace("    command:\n      - wget\n      - -qO-\n      - http://dash/\n", ""))
    assert fails(3, ran.replace("bay-floor_floor \n", "bay-floor_floor,bay-floor_uplink \n").replace("bay-floor_floor\n", "bay-floor_floor,bay-floor_uplink\n"))
    assert fails(3, "probe bay-floor_front \n" + ran)  # brought up with the profile


def test_module_05s_clue_is_in_the_second_file_and_not_on_the_page():
    """The archive holds the bay's clean file and the override docs/story.md records. Nothing the
    learner reads before unpacking it names the network, and the fabricator is Unit 2.2's 09-28 build."""
    module = _module("more-than-one-file")
    packed = re.search(r"^echo '([A-Za-z0-9+/=]+)' \| base64 --decode \| tar -xzf -$", module.lab.setup, re.M)[1]
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(packed))) as tar:
        files = {m.name: yaml.safe_load(tar.extractfile(m).read()) for m in tar.getmembers()}
    assert set(files) == {"compose.yaml", "compose.override.yaml"}
    bay, override = files["compose.yaml"], files["compose.override.yaml"]
    assert bay["services"]["fabricator"] == {"image": "meridian/fabricator:2026-09-28", "networks": ["floor"]}
    assert bay["networks"]["floor"] == {"internal": True} and "uplink" not in bay["networks"]
    assert override == {
        "services": {"fabricator": {"labels": {"added-by": "depot-sync", "added-on": "2026-09-30"}, "networks": ["uplink"]}},
        "networks": {"uplink": None},
    }
    raw = (UNIT / "05-more-than-one-file.md").read_text()
    lesson = raw.split("\n---\n", 1)[1]
    said = [module.lab.setup, lesson, raw.split("\nlab:")[0].split("title:")[1], *(m.text for m in module.comms.open)]
    assert not any("uplink" in text or "depot-sync" in text for text in said)
    build = re.search(r"^echo '[^']+' \| base64 --decode \| docker build -q -t meridian/fabricator:2026-09-28 -$", module.lab.setup, re.M)[0]
    assert build in _module("images-tags-and-digests").lab.setup


# --- 06 Capstone: the bay as one system (#529) --------------------------------------------------
@pytest.mark.criterion(529, "Module 06 of Unit 2.4 is complete content")
def test_module_06_is_complete():
    module = _module("capstone-the-bay-as-one-system")
    _is_complete_lab(module)
    assert module.lab.ai_review and module.lab.rubric
    assert real_catalog().unit_modules("compose")[5] is module and len(real_catalog().unit_modules("compose")) == 6
    assert module.comms.window.get("complete")  # finishing a unit plays a window event (#467)


@pytest.mark.criterion(529, "Unit 2.4 module 06's lab checks hold on any machine")
def test_module_06s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab from its own setup. The short forms, a CMD-SHELL test,
    another port, `:true` and CRLF pass. Each requirement left out or loosened doesn't."""
    module = _module("capstone-the-bay-as-one-system")
    examples = [box.example for box in module.lab.boxes]
    file, config, ran, locked = examples
    assert _passes(module, examples)

    def changed(text, old, new, count=-1):
        assert old in text, old
        return text.replace(old, new, count)

    shell_test = changed(
        config,
        "        - CMD\n        - pg_isready\n        - -h\n        - 127.0.0.1\n        - -U\n        - bay\n",
        "        - CMD-SHELL\n        - pg_isready -h 127.0.0.1 -U bay\n",
    )
    assert _passes(
        module,
        [
            changed(file, "POSTGRES_USER: \"bay\"\n      POSTGRES_PASSWORD: ", "- POSTGRES_USER=bay\n      - POSTGRES_PASSWORD=").replace("\n", "\r\n"),
            changed(shell_test, 'published: "8766"', 'published: "9766"').replace("\n", "\r\n"),
            ran.replace("\n", "\r\n"),
            changed(locked, "[no-new-privileges]", "[no-new-privileges:true]"),
        ],
    )

    def fails(box, text):
        pasted = list(examples)
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, changed(file, "PGPASSWORD: ${BAY_DB_PASSWORD:?set it in .env}", "PGPASSWORD: k-77-green", 1))
    assert fails(0, changed(file, ":?set it in .env", ""))
    assert fails(0, re.sub(r"(?m)^\s*#.*\n", "", file))  # no reason given for records
    assert _passes(module, [file + "# PGPASSWORD: comes from .env\n", config, ran, locked])
    long_mount = changed(config, "      - bind:\n          create_host_path: true\n        read_only: true", "      - read_only: true")
    assert _passes(module, [file, long_mount, ran, changed(locked, "user=hold", "user=hold:hold")])
    assert fails(1, changed(config, "        - -h\n        - 127.0.0.1\n", ""))  # asks over the socket
    records_end = "    image: postgres:16.15-alpine\n    networks:\n      store: null\n    restart: unless-stopped\n"
    ports = '    ports:\n      - host_ip: 127.0.0.1\n        mode: ingress\n        protocol: tcp\n        published: "5432"\n        target: 5432\n'
    assert fails(1, changed(config, records_end, records_end.replace("    restart", ports + "    restart")))
    assert fails(1, changed(config, records_end, records_end.replace("      store: null\n", "      front: null\n      store: null\n")))
    assert fails(1, changed(config, records_end, records_end.replace("      store: null\n", "      store: null\n      zone: null\n")))
    assert fails(1, changed(config, "      front: null\n      store: null\n", "      default: null\n      store: null\n"))
    assert fails(1, changed(config, "        read_only: true\n", ""))  # ./bay mounted writable
    assert fails(1, changed(config, "interval: 2s", "interval: 30s")) and fails(1, changed(config, "interval: 5s", "interval: 30s"))
    assert fails(1, changed(config, "    internal: true\n", ""))
    assert fails(1, changed(config, "service_healthy", "service_started"))
    assert fails(1, changed(config, "service_completed_successfully", "service_started"))
    assert fails(1, changed(config, "/healthz", "/crates"))
    assert fails(1, changed(config, "host_ip: 127.0.0.1\n        ", ""))
    assert fails(1, changed(config, "target: /var/lib/postgresql/data", "target: /var/lib/postgresql"))
    assert fails(2, changed(ran, "tables Exited (0)", "tables Exited (3)"))
    assert fails(2, changed(ran, "seconds (healthy)", "seconds (health: starting)"))
    assert fails(3, re.sub(r"(?m)^T-100.*\n", "", locked))  # the volume went, or was never mounted
    assert fails(3, changed(locked, "user=hold read-only=true", "user=hold read-only=false"))
    assert fails(3, changed(locked, "user=postgres", "user="))
    assert fails(3, changed(locked, "restart=no", "restart=unless-stopped"))
    assert fails(3, changed(locked, "restart=unless-stopped", "restart=no", 1))  # records


def test_module_06s_setup_leaves_the_file_to_the_learner():
    """It gives the scanner, its image and run 33's crates, and neither compose.yaml nor .env. The
    crates are the ones every earlier unit scanned, and the image is locked down as Unit 2.3 taught."""
    setup = _module("capstone-the-bay-as-one-system").lab.setup
    assert "compose" not in setup and ".env" not in setup and "#" not in setup
    scanned = _module("capstone-harden-the-scanner").lab.setup
    crates = re.findall(r"\('(C-\d+)', '(\w)', ([\d.]+), '([^']+)'\)", setup)
    assert crates == re.findall(r'"crate": "(C-\d+)".*?"deck": "(\w)", "mass": ([\d.]+), "consigned_by": "([^"]+)"', scanned)
    assert len(crates) == 4 and "IF NOT EXISTS" in setup and "ON CONFLICT DO NOTHING" in setup
    assert "USER hold" in setup and 'CMD ["python", "scanner.py"]' in setup and "signal.SIGTERM" in setup
