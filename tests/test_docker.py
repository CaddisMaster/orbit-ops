"""Unit 2.2, Docker fundamentals: what each module has to hold, beyond the rules every module
meets. Every module is a lab (#446): Docker can't run in the browser, so the learner pastes what
their own Docker printed, and these tests hold the checks to what any engine prints."""

import base64
import re

import pytest

from app import lab
from tests.conftest import real_catalog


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


# --- 01 What a container is (#447) ----------------------------------------------------------
@pytest.mark.criterion(447, "Module 01 of Unit 2.2 is complete content")
def test_module_01_is_complete():
    module = _module("what-a-container-is")
    _is_complete_lab(module)
    assert module.unit == "docker" and real_catalog().unit_modules("docker")[0] is module


@pytest.mark.criterion(447, "Module 01's lab checks hold on any machine")
def test_module_01s_lab_checks_hold_on_any_machine():
    """The example is a real run on Docker Engine 29 on Linux (arm64). Docker Desktop's banner,
    another architecture, other PIDs and a slower status line still pass; an engine that isn't
    running, a missing docker group, ps run on the host and a container run with --rm don't."""
    module = _module("what-a-container-is")
    version, hello, session, leftover = (box.example for box in module.lab.boxes)
    assert _passes(module, [version, hello, session, leftover])

    desktop = version.replace("Server: Docker Engine - Community", "Server: Docker Desktop 4.52.0 (210994)").replace("linux/arm64", "linux/amd64")
    slower = leftover.replace("Less than a second ago", "3 seconds ago")
    other_pids = session.replace("    9 root      0:00 ps", "   12 root      0:00 ps")
    assert _passes(module, [desktop, hello, other_pids, slower])

    def fails(box, text):
        pasted = [version, hello, session, leftover]
        pasted[box] = text
        return not _passes(module, pasted)

    client_only = version.split("\nServer:")[0] + "\nfailed to connect to the docker API at unix:///var/run/docker.sock; check if the path is correct and if the daemon is running"
    assert fails(0, client_only)
    assert fails(0, version.split("\nServer:")[0] + "\nCannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?")
    assert fails(0, version.split("\nServer:")[0] + "\npermission denied while trying to connect to the docker API at unix:///var/run/docker.sock")
    host_ps = session.replace("    1 root      0:00 sh\n", "    1 root      0:02 /sbin/init\n 2214 sean      0:00 -bash\n")
    assert fails(2, host_ps)
    assert fails(2, session.replace("v3.24", "v3.21"))  # an older alpine than the task's
    assert fails(3, "still here\ncargo-check\n")  # run with --rm: nothing left to list or remove


def test_module_01s_comms_count_what_the_lab_runs():
    module = _module("what-a-container-is")
    said = " ".join(m.text for m in module.comms.lab_done)
    runs = module.lab.task.count("docker run ")
    assert runs == 3 and f"TEST CONTAINERS: {runs} · LEFT BEHIND: 0" in said


# --- 02 Images, tags and digests (#448): clue 1 of Unit 2.2 -------------------------------------
@pytest.mark.criterion(448, "Module 02 of Unit 2.2 is complete content")
def test_module_02_is_complete():
    _is_complete_lab(_module("images-tags-and-digests"))


@pytest.mark.criterion(448, "Module 02's lab checks hold on any machine")
def test_module_02s_lab_checks_hold_on_any_machine():
    """The example is a real run on the containerd image store. The classic store's IDs, other IDs
    and a digest written with docker.io/library/ pass; a run by tag instead of digest's output, the
    evidence tag on the wrong image, or the old build's date pasted twice don't."""
    module = _module("images-tags-and-digests")
    digest, before, dates, after = (box.example for box in module.lab.boxes)
    assert _passes(module, [digest, before, dates, after])

    other_ids = [
        "docker.io/library/" + digest,
        before.replace("389709d98acf", "a1b2c3d4e5f6").replace("f13c985ad4da", "0f1e2d3c4b5a"),
        dates.replace("\n", "\r\n"),
        "stable a1b2c3d4e5f6\nevidence a1b2c3d4e5f6\n2026-09-28 0f1e2d3c4b5a\n",  # the other order
    ]
    assert _passes(module, other_ids)

    def fails(box, text):
        pasted = [digest, before, dates, after]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "alpine:3.24\n3.24.4\n")  # the name, not the digest
    assert fails(1, after)  # pasted after the evidence tag
    assert fails(2, "2026-09-28T07:12:00Z\n2026-09-28T07:12:00Z\n")
    assert fails(3, "evidence f13c985ad4da\nstable 389709d98acf\n2026-09-28 f13c985ad4da\n")  # tagged the old build


def test_module_02s_clue_is_what_the_setup_builds():
    """docs/story.md's clue 1: stable's created label says 2026-09-30, the 09-28 build's says 09-28, and
    the authors label and extra layer (module 10's clue) are already depot-sync's, so module 10 finds
    the same images. The build files are base64, so the setup on the page shows none of it."""
    import base64
    import re

    module = _module("images-tags-and-digests")
    setup = module.lab.setup
    built = {
        tag: base64.b64decode(encoded).decode()
        for encoded, tag in re.findall(r"^echo '([A-Za-z0-9+/=]+)' \| base64 --decode \| docker build -q -t meridian/fabricator:(\S+) -$", setup, re.M)
    }
    assert set(built) == {"2026-09-28", "stable"}
    assert 'org.opencontainers.image.created="2026-09-28T07:12:00Z"' in built["2026-09-28"]
    assert 'org.opencontainers.image.authors="fabrication bay"' in built["2026-09-28"] and "sync-agent" not in built["2026-09-28"]
    assert 'org.opencontainers.image.created="2026-09-30T03:47:00Z"' in built["stable"]
    assert 'org.opencontainers.image.authors="depot-sync"' in built["stable"] and "/usr/local/bin/sync-agent" in built["stable"]
    # Shown to copy, the setup gives none of it away (the reviewer's catch): the clues come from Docker.
    for clue in ("2026-09-30", "depot-sync", "sync-agent", "fabrication bay"):
        assert clue not in setup
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "2026-09-30T03:47Z" in said and "C-323" in said
    assert "C-323" not in " ".join(m.text for m in module.comms.complete)  # a clue a task finds stays out of complete
    assert "#" not in setup  # a pasted setup has no comments for zsh to trip on (#429)


# --- 03 A container's life (#449) -------------------------------------------------------------
@pytest.mark.criterion(449, "Module 03 of Unit 2.2 is complete content")
def test_module_03_is_complete():
    _is_complete_lab(_module("a-containers-life"))


@pytest.mark.criterion(449, "Module 03's lab checks hold on any machine")
def test_module_03s_lab_checks_hold_on_any_machine():
    """The example is a real run on Docker Engine 29.7.2. Other times and tick numbers, CRLF and a
    slower machine pass; the shortcuts and slips don't."""
    module = _module("a-containers-life")
    listing, logs, stopped, retried = (box.example for box in module.lab.boxes)
    assert _passes(module, [listing, logs, stopped, retried])

    later = [
        listing.replace("4 seconds", "12 seconds"),
        logs.replace("tick 3\ntick 4\ntick 5", "tick 11\ntick 12\ntick 13").replace("\n", "\r\n"),
        stopped.replace("Less than a second ago", "3 seconds ago"),
        retried,
    ]
    assert _passes(module, later)

    def fails(box, text):
        pasted = [listing, logs, stopped, retried]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "job-watch Up 4 seconds\njob-watch Up 4 seconds\n")  # never ran -a
    assert fails(1, "cutting panel 7\ntick 5\n")  # not --tail 3
    assert fails(1, "cutting panel 7\ntick 1\ntick 2\ntick 3\ntick 4\ntick 5\n")  # every tick: no --tail
    assert fails(2, "job-watch\njob-watch Exited (0) Less than a second ago\n")  # not what stop leaves
    assert fails(3, "0 exited\nattempt\n")  # no restart policy
    assert fails(3, "2 restarting\nattempt\nattempt\nattempt\n")  # inspected too soon


def test_module_03s_comms_quote_the_labs_figures():
    """MERIDIAN's lab_done line is what the examples show: exit 3, 137 and three restarts."""
    module = _module("a-containers-life")
    listing, _, stopped, retried = (box.example for box in module.lab.boxes)
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "Exited (3)" in listing and "job-fail: EXIT 3" in said
    assert "Exited (137)" in stopped and "job-watch: STOPPED, EXIT 137" in said
    assert retried.startswith("3 exited") and "job-retry: 3 RESTARTS, GAVE UP" in said
    assert "on-failure:3" in module.lab.task


# --- 04 Inside a running container (#450) ------------------------------------------------------
@pytest.mark.criterion(450, "Module 04 of Unit 2.2 is complete content")
def test_module_04_is_complete():
    _is_complete_lab(_module("inside-a-running-container"))


@pytest.mark.criterion(450, "Module 04's lab checks hold on any machine")
def test_module_04s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab on Docker Engine 29.7.2. Other PIDs, another order
    of Env entries and CRLF pass; the slips don't."""
    module = _module("inside-a-running-container")
    printed, ps, env, survives = (box.example for box in module.lab.boxes)
    assert _passes(module, [printed, ps, env, survives])

    other = [
        printed.replace("\n", "\r\n"),
        ps.replace("    7 root", "    9 root").replace("   14 root", "   21 root"),
        "BAY=fabrication\nSHIFT=night\nMODE=cutting\nTOLERANCE=0.2\nPATH=/usr/local/sbin:/usr/bin:/bin\n",
        survives,
    ]
    assert _passes(module, other)

    def fails(box, text):
        pasted = [printed, ps, env, survives]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "fabrication\nnight\n\n\n")  # no --env-file: printenv prints nothing for those
    assert fails(0, 'fabrication\nnight\n"cutting"\n"0.2"\n')  # quotes in the env file are kept
    host_ps = "  PID TTY          TIME CMD\n 2214 pts/0    00:00:00 bash\n 2301 pts/0    00:00:00 ps\n"
    assert fails(1, host_ps)  # ps run on the machine, not with exec
    assert fails(2, env.replace("MODE=cutting\nTOLERANCE=0.2\n", ""))
    assert fails(3, "bay-controller\nbay-controller\ncat: can't open '/tmp/calibration': No such file or directory\n")
    assert fails(3, "calibrated\nbay-controller\ncalibrated\n")  # the last run reused the container


def test_module_04s_setup_is_the_settings_the_checks_expect():
    module = _module("inside-a-running-container")
    assert "printf 'MODE=cutting\\nTOLERANCE=0.2\\n' > bay.env" in module.lab.setup
    assert "#" not in module.lab.setup
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "SETTINGS PASSED IN: 4" in said and module.lab.task.count("-e ") == 2


# --- 05 Ports and networks (#451) --------------------------------------------------------------
@pytest.mark.criterion(451, "Module 05 of Unit 2.2 is complete content")
def test_module_05_is_complete():
    _is_complete_lab(_module("ports-and-networks"))


@pytest.mark.criterion(451, "Module 05's lab checks hold on any machine")
def test_module_05s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab on Docker Engine 29.7.2. Another free port and CRLF
    pass; publishing on every address, a missing --network and a reachable default network don't."""
    module = _module("ports-and-networks")
    port, page, by_name, default = (box.example for box in module.lab.boxes)
    assert _passes(module, [port, page, by_name, default])
    assert _passes(module, ["80/tcp -> 127.0.0.1:18088\r\n", page.replace("\n", "\r\n"), by_name, default])

    def fails(box, text):
        pasted = [port, page, by_name, default]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "80/tcp -> 0.0.0.0:8088\n80/tcp -> [::]:8088\n")  # -p 8088:80, every address
    assert fails(0, "80/tcp -> 127.0.0.1:8088\n80/tcp -> 0.0.0.0:8089\n")  # a second, open binding
    assert fails(2, "wget: bad address 'scanner'\n")  # the asking container wasn't on bay-net
    assert fails(3, "<title>Welcome to nginx!</title>\n")  # step 5 run with --network bay-net


# --- 06 Volumes and bind mounts (#452) ---------------------------------------------------------
@pytest.mark.criterion(452, "Module 06 of Unit 2.2 is complete content")
def test_module_06_is_complete():
    _is_complete_lab(_module("volumes-and-bind-mounts"))


@pytest.mark.criterion(452, "Module 06's lab checks hold on any machine")
def test_module_06s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab on Docker Engine 29.7.2 on Linux. A Mac's uid 501,
    Git Bash's large uids and CRLF pass; a > that replaced job 1, a mount without ./ (an empty
    volume), one without :ro, a --user that didn't take, runs pasted out of order, and a volume left
    behind don't. Box 3 reads id -u, not file owners, which Docker Desktop maps its own way."""
    module = _module("volumes-and-bind-mounts")
    log, spec, uids, after = (box.example for box in module.lab.boxes)
    assert _passes(module, [log, spec, uids, after])
    assert _passes(module, [log.replace("\n", "\r\n"), spec, uids.replace("1000", "501").replace("\n", "\r\n"), after])
    assert _passes(module, [log, spec, uids.replace("1000", "197609"), after])

    def fails(box, text):
        pasted = [log, spec, uids, after]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "job 2: bracket\n")  # the second job used >
    assert fails(0, "job 2: bracket\njob 1: hull plate\n")
    assert fails(1, "sh: can't create /specs/spec.txt: Read-only file system\n")  # -v bay-specs:/specs
    assert fails(1, "tolerance 0.1 mm\n")  # no :ro, so the write worked
    assert fails(2, uids.replace("1000", "0"))  # --user didn't take, or Docker run as root
    assert fails(2, "1000\n0\nmade-as-me\nmade-inside\nspec.txt\n")  # pasted in the wrong order
    assert fails(2, "0\n1000\nmade-as-me\nspec.txt\n")  # the first run's file isn't there
    assert fails(3, "DRIVER    VOLUME NAME\nlocal     fab-log\n")


def test_module_06s_comms_count_what_the_lab_runs():
    """MERIDIAN's lab_done line counts the jobs and the containers that touch fab-log."""
    module = _module("volumes-and-bind-mounts")
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "2 JOBS KEPT ACROSS 3 CONTAINERS" in said
    task = module.lab.task
    assert task.count("-v fab-log:/log") == 3 and task.count('echo "job ') == 2


# --- 07 Your first Dockerfile (#453) ------------------------------------------------------------
@pytest.mark.criterion(453, "Module 07 of Unit 2.2 is complete content")
def test_module_07_is_complete():
    _is_complete_lab(_module("your-first-dockerfile"))


@pytest.mark.criterion(453, "Module 07's lab checks hold on any machine")
def test_module_07s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab on Docker Engine 29.7.2 with BuildKit. A lowercase
    Dockerfile, COPY . ., python3 (the image has both names), the summary last (as with -t) and CRLF
    pass; a moving tag, shell-form CMD,
    options given without the command, and an image built without RUN don't."""
    module = _module("your-first-dockerfile")
    dockerfile, everything, deck_c, inside = (box.example for box in module.lab.boxes)
    assert _passes(module, [dockerfile, everything, deck_c, inside])
    lower = dockerfile.replace("FROM", "from").replace("COPY bay_report.py received.csv ./", "copy . .")
    summary_last = everything.replace("14 crates, 306.0 kg\n", "") + "14 crates, 306.0 kg\n"
    assert _passes(module, [lower.replace("\n", "\r\n"), summary_last, deck_c.replace("\n", "\r\n"), inside])
    assert _passes(module, [dockerfile.replace('"python"', '"python3"').replace("RUN python ", "RUN python3 "), everything, deck_c, inside])

    def fails(box, text):
        pasted = [dockerfile, everything, deck_c, inside]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, dockerfile.replace("python:3.14.10-slim", "python:3-slim"))
    assert fails(0, dockerfile.replace('CMD ["python", "bay_report.py", "received.csv"]', "CMD python bay_report.py received.csv"))
    assert fails(2, 'docker: Error response from daemon: failed to create task for container: exec: "--deck": executable file not found in $PATH\n')
    assert fails(2, everything)  # CMD ran: no command after the image
    assert fails(3, inside.replace("__pycache__\n", ""))


def test_module_07s_figures_are_what_the_setup_gives():
    """MERIDIAN's lab_done line and the checks quote the report over the setup's CSV."""
    module = _module("your-first-dockerfile")
    rows = [line.split(",") for line in module.lab.setup.split("cat > received.csv <<'CSV'\n")[1].split("\nCSV")[0].splitlines()[1:]]
    masses = [float(r[3]) for r in rows]
    deck_c = [float(r[3]) for r in rows if r[2] == "C" and float(r[3]) >= 10]
    assert f"{len(masses)} crates, {sum(masses)} kg" == "14 crates, 306.0 kg"
    assert f"{len(deck_c)} crates, {sum(deck_c)} kg" == "3 crates, 87.75 kg"
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "14 CRATES, 306.0 KG" in said and "3 CRATES, 87.75 KG" in said


# --- 08 Layers and the build cache (#454) -------------------------------------------------------
LEGACY_SLOW = """Step 3/5 : COPY . .
 ---> 1c2d3e4f5a6b
Step 4/5 : RUN pip install --no-cache-dir -r requirements.txt
 ---> Running in 0a1b2c3d4e5f
Successfully installed certifi-2026.10.23 charset-normalizer-3.5.2 idna-3.20 requests-2.34.2 urllib3-2.8.0
Successfully built 5bb80d391996
Successfully tagged bay-cache:latest
"""
LEGACY_FAST = """Step 3/6 : COPY requirements.txt .
 ---> Using cache
 ---> d2f7ec825eed
Step 4/6 : RUN pip install --no-cache-dir -r requirements.txt
 ---> Using cache
 ---> d47b9dd93cc0
Step 5/6 : COPY . .
 ---> 843812632acf
Successfully built 5bb80d391996
Successfully tagged bay-cache:latest
"""
TERMINAL_FAST = """[+] Building 0.4s (10/10) FINISHED                                docker:desktop-linux
 => [internal] load build definition from Dockerfile                              0.0s
 => CACHED [2/5] WORKDIR /app                                                     0.0s
 => CACHED [3/5] COPY requirements.txt .                                          0.0s
 => CACHED [4/5] RUN pip install --no-cache-dir -r requirements.txt               0.0s
 => [5/5] COPY . .                                                                0.0s
 => => naming to docker.io/library/bay-cache:latest                               0.0s
"""
TERMINAL_SLOW = TERMINAL_FAST.replace(" => CACHED [4/5] RUN pip", " => [4/5] RUN pip")


@pytest.mark.criterion(454, "Module 08 of Unit 2.2 is complete content")
def test_module_08_is_complete():
    _is_complete_lab(_module("layers-and-the-build-cache"))


@pytest.mark.criterion(454, "Module 08's lab checks hold on any machine")
def test_module_08s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab with BuildKit's plain output on Docker Engine 29.7.2.
    BuildKit in a terminal and the older builder (shaped from real runs of each) pass too, as do
    CRLF and amd64 wheels. A slow rebuild in box 2, a fast one in box 1, *.md alone, and the
    unreordered history don't."""
    module = _module("layers-and-the-build-cache")
    slow, fast, files, history = (box.example for box in module.lab.boxes)
    assert _passes(module, [slow, fast, files, history])
    assert _passes(module, [LEGACY_SLOW, LEGACY_FAST, files, history])
    assert _passes(module, [TERMINAL_SLOW, TERMINAL_FAST, files.replace("\n", "\r\n"), history.replace("\n", "\r\n")])
    assert _passes(module, [slow.replace("aarch64", "x86_64"), fast, files, history])

    def fails(box, text):
        pasted = [slow, fast, files, history]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, fast)  # the slow build was already fast: reordered too early
    assert fails(1, slow)  # not reordered: pip ran again
    assert fails(1, TERMINAL_SLOW)
    assert fails(2, files + "./docs/calibration.md\n")  # *.md, not **/*.md
    assert fails(2, files + "./bay.env\n")
    assert fails(3, "CMD [\"python\" \"app.py\"]\nRUN /bin/sh -c pip install --no-cache-dir -r…\nCOPY . . # buildkit\nWORKDIR /app\n")


def test_module_08s_setup_is_what_the_lab_and_comms_say():
    """The setup's slow Dockerfile copies everything before installing; the comms count its
    five pinned packages and its two .md files."""
    module = _module("layers-and-the-build-cache")
    setup = module.lab.setup
    assert "COPY . .\\nRUN pip install" in setup
    assert setup.count("==") == 5 and setup.count(".md") == 2
    assert "PACKAGES REINSTALLED: 5" in " ".join(m.text for m in module.comms.open)
    assert "2 .md FILES" in " ".join(m.text for m in module.comms.lab_done)


# --- 09 When a container won't start (#455) -----------------------------------------------------
@pytest.mark.criterion(455, "Module 09 of Unit 2.2 is complete content")
def test_module_09_is_complete():
    _is_complete_lab(_module("when-a-container-wont-start"))


@pytest.mark.criterion(455, "Module 09's lab checks hold on any machine")
def test_module_09s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab on Docker Engine 29.7.2 (runc). Another container ID,
    file date and CRLF pass; a cutter that ran, a stop in place of an OOM kill, a script made
    executable before step 2, and a fix pasted without the name clash don't."""
    module = _module("when-a-container-wont-start")
    cutter, sorter, press, fixed = (box.example for box in module.lab.boxes)
    assert _passes(module, [cutter, sorter, press, fixed])
    other = fixed.replace(fixed.split('by container "')[1].split('"')[0], "0" * 64)
    assert _passes(module, [cutter.replace("Nov 17 20:27", "Dec  2 08:05").replace("\n", "\r\n"), sorter, press, other])

    def fails(box, text):
        pasted = [cutter, sorter, press, fixed]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "cutter: 3 hull plates cut\nexit 0\nexited 0 false\n-rwxr-xr-x    1 root     root   43 Nov 17 20:27 cut.sh\n")
    assert fails(2, "exit 137\n137 false\n")  # docker stop, not the memory limit
    assert fails(2, "exit 0\n0 false\n")  # no limit: tail was stopped some other way
    assert fails(3, "cutter: 3 hull plates cut\nexit 0\n")  # removed first: no clash shown
    assert fails(3, fixed.replace("cutter: 3 hull plates cut\nexit 0", "docker: Error response from daemon: … permission denied\nexit 126"))


def test_module_09s_setup_breaks_the_cutter_and_comms_say_how():
    """The setup's Dockerfile takes the script's x bit away itself, so the 126 is the same on any
    machine; MERIDIAN's lab_done names the three codes the boxes check."""
    module = _module("when-a-container-wont-start")
    assert "RUN chmod 644 /app/cut.sh" in module.lab.setup
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "126" in said and "127" in said and "137, OOMKilled" in said


# --- 10 Capstone: ship the scanner (#456) ---------------------------------------------------------
def _fabricator_builds(module):
    """The setup's base64 Dockerfiles and the tag each one builds."""
    return re.findall(r"echo '([A-Za-z0-9+/=]+)' \| base64 --decode \| docker build -q -t (meridian/fabricator:[\w.-]+) -", module.lab.setup)


@pytest.mark.criterion(456, "Module 10 of Unit 2.2 is complete content")
def test_module_10_is_complete():
    module = _module("capstone-ship-the-scanner")
    _is_complete_lab(module)
    assert module.lab.ai_review and module.lab.rubric
    assert real_catalog().unit_modules("docker")[-1] is module


@pytest.mark.criterion(467, "Finishing Unit 2.2 plays a window event")
def test_finishing_the_docker_unit_plays_a_window_event():
    last = real_catalog().unit_modules("docker")[-1]
    assert last.comms.window.get("complete")


@pytest.mark.criterion(456, "Module 10's lab checks hold on any machine")
def test_module_10s_lab_checks_hold_on_any_machine():
    """The examples are a real run of the lab from its own setup on Docker Engine 29.7.2. Records
    and logs in either order, a digest-pinned FROM, COPY . . after the install, the legacy builder's
    history text, amd64's Alpine and CRLF pass. CMD in place of ENTRYPOINT, pip before the
    requirements COPY, a scanner the tool couldn't reach, a stale scanner, the records missing from
    the volume, and a truncated history don't."""
    module = _module("capstone-ship-the-scanner")
    dockerfile, scans, records, clue = (box.example for box in module.lab.boxes)
    assert _passes(module, [dockerfile, scans, records, clue])
    reordered = "\n".join(sorted(scans.splitlines(), key=lambda line: line.startswith("{"))) + "\n"
    pinned = dockerfile.replace("python:3.14.10-slim", "python:3.14.10-slim@sha256:" + "a" * 64)
    legacy = clue.replace("RUN /bin/sh -c head", "/bin/sh -c head").replace("alpine-minirootfs-3.24.4-aarch64", "alpine-minirootfs-3.24.4-x86_64")
    assert _passes(module, [pinned.replace("COPY scan_crate.py .", "COPY . ."), reordered.replace("\n", "\r\n"), records, legacy])

    def fails(box, text):
        pasted = [dockerfile, scans, records, clue]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, dockerfile.replace("ENTRYPOINT", "CMD"))
    assert fails(0, "FROM python:3.14.10-slim\nWORKDIR /app\nCOPY . .\nRUN pip install --no-cache-dir -r requirements.txt\nENTRYPOINT [\"python\", \"scan_crate.py\"]\n")
    assert fails(1, "WARNING C-321: try 1 of 3 failed: ConnectionError, retrying in 0.5 s\n")
    assert fails(1, scans.replace("WARNING C-323: try 1 of 3 failed: 503, retrying in 0.5 s\n", ""))  # the scanner wasn't restarted
    assert fails(2, "cat: can't open '/records/run33.jsonl': No such file or directory\n")
    assert fails(3, clue.replace("/usr/local/bin/sync-agent && chmod 755 /usr/local/bin/sync-agent # buildkit", "/…"))


def test_module_10s_clue_images_are_module_02s():
    """The capstone rebuilds exactly the images module 02 built, so clue 2 is the same whichever
    module made them; and the authors labels are the story's (docs/story.md)."""
    builds = _fabricator_builds(_module("capstone-ship-the-scanner"))
    assert builds == _fabricator_builds(_module("images-tags-and-digests"))
    files = {tag: base64.b64decode(data).decode() for data, tag in builds}
    assert 'org.opencontainers.image.authors="fabrication bay"' in files["meridian/fabricator:2026-09-28"]
    assert 'org.opencontainers.image.authors="depot-sync"' in files["meridian/fabricator:stable"]
    assert "/usr/local/bin/sync-agent" in files["meridian/fabricator:stable"]
    assert "sync-agent" not in files["meridian/fabricator:2026-09-28"]
    said = " ".join(m.text for m in _module("capstone-ship-the-scanner").comms.lab_done)
    assert "AUTHORS: depot-sync" in said and "sync-agent" in said


def test_module_10s_setup_is_unit_2_1s_tool_with_its_settings():
    """The bay's scan_crate.py is Unit 2.1's capstone, plus SCANNER_URL and RECORDS; its pins are
    Unit 2.1 module 10's; and its scanner listens on every address, as a container's must."""
    setup = _module("capstone-ship-the-scanner").lab.setup
    unit_2_1 = _module("retries-and-logging").lab.boxes[-1].example
    assert 'os.environ.get("SCANNER_URL", "http://127.0.0.1:8766")' in setup
    assert 'os.environ.get("RECORDS")' in setup
    for line in ("TRIES = 3", 'logging.basicConfig(level=level, format="%(levelname)s %(message)s")', "time.sleep(delay)"):
        assert line in unit_2_1 and line in setup
    for pin in ("certifi==2026.10.23", "charset-normalizer==3.5.2", "idna==3.20", "requests==2.34.2", "urllib3==2.8.0"):
        assert pin in setup and pin in "\n".join(box.example for box in _module("venv-and-pip").lab.boxes)
    assert '("0.0.0.0", 8766)' in setup and '("127.0.0.1", 8766)' not in setup


# --- #502: the bay's 09-28 build runs as fab, for Unit 2.3 module 03's clue ----------------------
@pytest.mark.criterion(502, "The bay's 09-28 fabricator build runs as fab")
def test_the_09_28_build_runs_as_fab_and_stable_as_root():
    """One definition of the bay's images (#502): the 09-28 build adds fab and switches to it, stable
    has no USER, so its Config.User is empty and it runs as root. Built for real on Docker Engine
    29.7.2: Config.User fab, uid=1000(fab); stable empty, uid=0(root)."""
    for slug in ("images-tags-and-digests", "capstone-ship-the-scanner"):
        files = {tag: base64.b64decode(data).decode() for data, tag in _fabricator_builds(_module(slug))}
        good, stable = files["meridian/fabricator:2026-09-28"], files["meridian/fabricator:stable"]
        assert "RUN adduser -D fab\nUSER fab\n" in good, slug
        assert good.index("USER fab") < good.index("CMD"), slug
        assert "USER" not in stable and "adduser" not in stable, slug


@pytest.mark.criterion(502, "Unit 2.2 still passes on the new images")
def test_unit_22s_fabricator_labs_pass_on_the_new_images():
    """Module 02's examples are a real run on #502's images (new IDs, the newer build listed first);
    module 10's read only labels and stable's history, which #502 didn't change, and were checked
    against the new images too."""
    for slug in ("images-tags-and-digests", "capstone-ship-the-scanner"):
        module = _module(slug)
        assert _passes(module, [box.example for box in module.lab.boxes]), slug
    before = _module("images-tags-and-digests").lab.boxes[1].example
    assert before == "2026-09-28 f13c985ad4da\nstable 389709d98acf\n"
