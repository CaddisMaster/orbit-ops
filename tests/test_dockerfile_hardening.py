"""Unit 2.3, Dockerfile hardening & multi-stage builds: what each module has to hold, beyond the
rules every module meets. Every module is a lab (#502), like Unit 2.2's: the learner pastes what
their own Docker printed, and these tests hold the checks to what any engine prints."""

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


# --- 01 Where an image's bytes go (#503) --------------------------------------------------------
@pytest.mark.criterion(503, "Module 01 of Unit 2.3 is complete content")
def test_module_01_is_complete():
    module = _module("where-an-images-bytes-go")
    _is_complete_lab(module)
    assert module.unit == "dockerfile-hardening" and real_catalog().unit_modules("dockerfile-hardening")[0] is module


@pytest.mark.criterion(503, "Module 01's lab checks hold on any machine")
def test_module_01s_lab_checks_hold_on_any_machine():
    """The examples are a real run on Docker Engine 29.10 (BuildKit, containerd store, arm64). The
    older builder's history text, amd64's base layer, the classic store's sizes, another fingerprint
    and CRLF pass. A file that's still there, a fat history without --no-trunc, a trim that kept its
    own rm layer, a cutter that lost calibration.id, and a missing tag don't. No check reads a size."""
    module = _module("where-an-images-bytes-go")
    gone, fat, trim, sizes = (box.example for box in module.lab.boxes)
    assert _passes(module, [gone, fat, trim, sizes])

    def legacy(history):
        return history.replace(" RUN /bin/sh -c", " /bin/sh -c").replace(" # buildkit", "").replace(" CMD [", " /bin/sh -c #(nop)  CMD [")

    other = [
        gone.replace("\n", "\r\n"),
        legacy(fat).replace("'arm64'", "'amd64'").replace("60MB", "60.1MB"),
        trim.replace(" && ", "  && "),  # joined over several lines with a backslash, as the lesson shows
        sizes.replace("82198190d538", "40e7c7f5c409").replace("204MB", "163MB").replace("324MB", "223MB"),
    ]
    assert _passes(module, other)
    assert _passes(module, [gone, fat, legacy(trim), sizes])

    def fails(box, text):
        pasted = [gone, fat, trim, sizes]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "/tmp/calibration.bin\n")  # the archive still there
    assert fails(1, fat.replace("/dev/urandom > /tmp/calibration.bin # buildkit", "/dev/urandom…"))  # truncated
    assert fails(2, fat)  # trim pasted from the fat image: rm in its own layer
    assert fails(2, trim.replace(" && rm /tmp/calibration.bin", ""))  # never deleted
    assert fails(3, sizes.replace("cutter: ready, calibration 82198190d538", "FileNotFoundError: [Errno 2] No such file or directory: 'calibration.id'"))
    assert fails(3, "cutter: ready, calibration 82198190d538\nfat 324MB\n")  # trim never built


def test_module_01s_figures_are_what_the_setup_makes():
    """MERIDIAN's 60 MB is the setup's head -c, and the fingerprint is the 12 characters cut keeps."""
    module = _module("where-an-images-bytes-go")
    assert "head -c 60000000 /dev/urandom" in module.lab.setup and "cut -c1-12" in module.lab.setup
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "CALIBRATION ARCHIVE: 60 MB" in said
    assert "#" not in module.lab.setup  # a pasted setup has no comments for zsh to trip on (#429)


# --- 02 Multi-stage builds (#504) ---------------------------------------------------------------
@pytest.mark.criterion(504, "Module 02 of Unit 2.3 is complete content")
def test_module_02_is_complete():
    module = _module("multi-stage-builds")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("dockerfile-hardening")[1] is module


@pytest.mark.criterion(504, "Module 02's lab checks hold on any machine")
def test_module_02s_lab_checks_hold_on_any_machine():
    """The examples are a real run on Docker Engine 29.10 (arm64). A lowercase `as`, a named final
    stage, a WORKDIR in it, a folder as COPY's destination, the classic store's sizes and CRLF pass.
    A one-stage Dockerfile, a final stage that installs gcc, or one with no CMD of its own, an image
    that still has gcc, and a missing --target build don't."""
    module = _module("multi-stage-builds")
    single, dockerfile, multi, build = (box.example for box in module.lab.boxes)
    assert _passes(module, [single, dockerfile, multi, build])

    other = dockerfile.replace("AS build", "as build").replace("FROM alpine:3.24\n", "FROM alpine:3.24 AS final\nWORKDIR /srv\n")
    other = other.replace("/usr/local/bin/gauge\nCMD", "/usr/local/bin/\nCMD")
    assert _passes(module, [single.replace("\n", "\r\n"), other, multi, build.replace("13.6MB", "8.61MB").replace("257MB", "201MB")])
    for cmd in ("CMD gauge", 'CMD ["/usr/local/bin/gauge"]'):  # shell form and the full path run it too
        assert _passes(module, [single, dockerfile.replace('CMD ["gauge"]', cmd), multi, build])
    assert _passes(module, [single, dockerfile.replace("FROM alpine:3.24\n", "FROM alpine:3.24\n# no apk here\n"), multi, build])

    def fails(box, text):
        pasted = [single, dockerfile, multi, build]
        pasted[box] = text
        return not _passes(module, pasted)

    one_stage = 'FROM alpine:3.24\nRUN apk add --no-cache gcc musl-dev\nWORKDIR /src\nCOPY gauge.c .\nRUN gcc -O2 -o /usr/local/bin/gauge gauge.c\nCMD ["gauge"]\n'
    assert fails(1, one_stage)
    assert fails(1, dockerfile.replace("FROM alpine:3.24\n", "FROM alpine:3.24\nRUN apk add --no-cache gcc musl-dev\n"))
    assert fails(1, dockerfile.replace('CMD ["gauge"]\n', ""))  # the final stage has no CMD of its own
    assert fails(1, dockerfile.replace("COPY --from=build", "COPY"))
    assert fails(2, "ls: /usr/bin/gcc: No such file or directory\n")  # no CMD: the bare run printed nothing
    assert fails(2, "gauge: hull pressure nominal\n/usr/bin/gcc\n")  # still the one-stage image
    assert fails(3, "ls: /usr/bin/gcc: No such file or directory\nmulti 13.6MB\nsingle 257MB\n")


def test_module_02s_setup_is_the_one_stage_build():
    module = _module("multi-stage-builds")
    assert "FROM alpine:3.24\\nRUN apk add --no-cache gcc musl-dev" in module.lab.setup
    assert " AS " not in module.lab.setup and "--from" not in module.lab.setup
    assert "#" not in module.lab.setup  # a pasted setup has no comments for zsh to trip on (#429)


# --- 03 Not as root (#505): clue 3 of the manifest thread -----------------------------------------
@pytest.mark.criterion(505, "Module 03 of Unit 2.3 is complete content")
def test_module_03_is_complete():
    module = _module("not-as-root")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("dockerfile-hardening")[2] is module


@pytest.mark.criterion(505, "Module 03's lab checks hold on any machine")
def test_module_03s_lab_checks_hold_on_any_machine():
    """The examples are a real run on Docker Engine 29.10 (arm64). Another uid, a split RUN, useradd
    options, another umask, dates and CRLF pass. The root image pasted as the user one, a chmod 777,
    USER above the chown, the code given to scanner, and a 09-28 image from before #502 don't."""
    module = _module("not-as-root")
    root, dockerfile, user, clue = (box.example for box in module.lab.boxes)
    assert _passes(module, [root, dockerfile, user, clue])

    split = dockerfile.replace(
        "RUN useradd scanner && mkdir reports && chown scanner:scanner reports\n",
        "RUN useradd --no-create-home --uid 10001 scanner\nRUN mkdir reports\nRUN chown scanner:scanner reports\n",
    )
    other_user = user.replace("uid 1000", "uid 10001").replace("-rw-r--r--", "-rw-rw-r--").replace("Dec  8 19:59", "Jan 14 07:02")
    other_clue = clue.replace("uid=1000(fab)", "uid=1001(fab)")
    owner_only = user.replace("scanner scanner 4096", "scanner root    4096")  # chown scanner reports: right too
    assert _passes(module, [root, dockerfile.replace("chown scanner:scanner", "chown scanner"), owner_only, clue])
    assert _passes(module, [root.replace("\n", "\r\n"), split, other_user, other_clue])

    def fails(box, text):
        pasted = [root, dockerfile, user, clue]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(1, dockerfile.replace("mkdir reports && chown scanner:scanner reports", "chmod -R 777 /app"))
    assert fails(1, dockerfile.replace("RUN useradd scanner && mkdir reports && chown scanner:scanner reports\nUSER scanner\n", "RUN useradd scanner\nUSER scanner\nRUN mkdir reports && chown scanner:scanner reports\n"))
    assert fails(2, root)  # the root image's output
    assert fails(2, user.replace("-rw-r--r-- 1 root    root ", "-rw-r--r-- 1 scanner scanner "))  # COPY --chown on the code
    assert fails(2, "scanner: running as scanner, uid 1000\nPermissionError: [Errno 13] Permission denied: 'reports'\n")
    assert fails(3, clue.replace("user=fab", "user=").replace("uid=1000(fab) gid=1000(fab) groups=1000(fab)", "uid=0(root) gid=0(root)"))  # pre-#502 image


def test_module_03s_fabricator_images_are_unit_22s():
    """#502: one definition of the bay's images. Module 03 always rebuilds both (no `|| ` guard, unlike
    Unit 2.2 module 10), from exactly module 02's lines, so the 09-28 build runs as fab here."""
    pattern = r"echo '([A-Za-z0-9+/=]+)' \| base64 --decode \| docker build -q -t (meridian/fabricator:[\w.-]+) -"
    here = _module("not-as-root").lab.setup
    assert re.findall(pattern, here) == re.findall(pattern, _module("images-tags-and-digests").lab.setup)
    assert "|| echo" not in here
    for clue in ("fabrication bay", "depot-sync", "sync-agent", "USER fab"):
        assert clue not in here  # the setup shows no clue: Docker does
    assert "#" not in here  # a pasted setup has no comments for zsh to trip on (#429)


def test_module_03s_clue_is_found_by_the_lab_and_said_in_lab_done():
    module = _module("not-as-root")
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "USER fab" in said and "root" in said and "sync-agent" in said
    complete = " ".join(m.text for m in module.comms.complete)
    assert "fab" not in complete.split() and "sync-agent" not in complete  # a clue a task finds stays out of complete (#422)


def test_module_03s_lesson_example_isnt_the_labs_answer():
    """The lesson teaches with relay and spool, so step 4's scanner and reports are the learner's to put
    together; and the clue box's `says`, listed after every submit, names no finding."""
    module = _module("not-as-root")
    assert "scanner:scanner reports" not in module.body_html and "chown relay:relay spool" in module.body_html
    said = " ".join(c.says for box in module.lab.boxes[3:] for c in box.checks)
    assert "fab" not in said.split() and "root" not in said


# --- 04 Locked down at run time (#506) ----------------------------------------------------------
@pytest.mark.criterion(506, "Module 04 of Unit 2.3 is complete content")
def test_module_04_is_complete():
    module = _module("locked-down-at-run-time")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("dockerfile-hardening")[3] is module


@pytest.mark.criterion(506, "Module 04's lab checks hold on any machine")
def test_module_04s_lab_checks_hold_on_any_machine():
    """The examples are a real run on Docker Engine 29.10 (runc). Busybox's touch message, the flags
    written with `=`, `-m`, `no-new-privileges:true`, a lowercase `all`, another prompt and CRLF pass.
    A run that wasn't read-only, a /tmp that wasn't writable, capabilities kept, and a locked-down
    command missing a flag don't."""
    module = _module("locked-down-at-run-time")
    ro, tmpfs, caps, full = (box.example for box in module.lab.boxes)
    assert _passes(module, [ro, tmpfs, caps, full])

    busybox = tmpfs.replace("touch: cannot touch '/app/note': Read-only file system", "touch: /app/note: Read-only file system")
    written_out = full.replace("$ docker run --rm --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 128m",
                               "sean@bay:~$ docker run --rm --read-only --tmpfs=/tmp --cap-drop=all --security-opt=no-new-privileges:true -m 128m")
    assert _passes(module, [ro.replace("\n", "\r\n"), busybox, caps, written_out])
    assert _passes(module, [ro, tmpfs, caps, full.replace("--memory 128m", "--memory=128M").replace("no-new-privileges ", "no-new-privileges=true ")])
    assert fails_nnp_off(module, [ro, tmpfs, caps, full])

    def fails(box, text):
        pasted = [ro, tmpfs, caps, full]
        pasted[box] = text
        return not _passes(module, pasted)

    assert fails(0, "scanner: 3 crates scanned, 0 alarms\n")  # not read-only
    assert fails(1, ro)  # no tmpfs
    assert fails(1, "scanner: 3 crates scanned, 0 alarms\n")  # the touch left out
    assert fails(2, "chown: allowed\nchown: allowed\n")  # capabilities kept
    for flag in ("--read-only ", "--tmpfs /tmp ", "--cap-drop ALL ", "--security-opt no-new-privileges ", "--memory 128m ", "--pids-limit 50 "):
        assert fails(3, full.replace(flag, "")), flag


def fails_nnp_off(module, pasted):
    """no-new-privileges set to false is the flag switched off, not on."""
    off = pasted[:3] + [pasted[3].replace("no-new-privileges ", "no-new-privileges:false ")]
    return not _passes(module, off)


def test_module_04s_setup_runs_as_scanner_and_writes_tmp():
    module = _module("locked-down-at-run-time")
    assert "USER scanner" in module.lab.setup and "/tmp/scan-work.txt" in module.lab.setup
    assert "#" not in module.lab.setup  # a pasted setup has no comments for zsh to trip on (#429)
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "MEMORY 128M" in said and "PIDS 50" in said and "CAPABILITIES: 0" in said


# --- 05 Health and stopping (#507) --------------------------------------------------------------
@pytest.mark.criterion(507, "Module 05 of Unit 2.3 is complete content")
def test_module_05_is_complete():
    module = _module("health-and-stopping")
    _is_complete_lab(module)
    assert real_catalog().unit_modules("dockerfile-hardening")[4] is module


@pytest.mark.criterion(507, "Module 05's lab checks hold on any machine")
def test_module_05s_lab_checks_hold_on_any_machine():
    """The examples are a real run on Docker Engine 29.10 (runc). A healthcheck over two lines,
    `localhost`, `python3`, a space for `=`, other ages in STATUS, and CRLF pass. No healthcheck, a
    shell-form CMD left in, a status that never turned healthy, and a shell-form beacon that exited
    by itself don't. No check reads a time."""
    module = _module("health-and-stopping")
    dockerfile, health, stopped = (box.example for box in module.lab.boxes)
    assert _passes(module, [dockerfile, health, stopped])

    split = dockerfile.replace("--start-period=10s CMD", "--start-period=10s \\\n    CMD")
    other = split.replace("127.0.0.1", "localhost").replace('["python", "beacon.py"]', '["python3", "/app/beacon.py"]').replace("--interval=2s", "--interval 2s")
    aged = stopped.replace("Less than a second ago", "3 seconds ago").replace("15 seconds ago", "About a minute ago")
    assert _passes(module, [other.replace("\n", "\r\n"), health.replace("\n", "\r\n"), aged])

    def fails(box, text):
        pasted = [dockerfile, health, stopped]
        pasted[box] = text
        return not _passes(module, pasted)

    healthcheck = next(line for line in dockerfile.splitlines() if line.startswith("HEALTHCHECK"))
    assert fails(0, dockerfile.replace(healthcheck + "\n", ""))
    assert fails(0, dockerfile.replace('CMD ["python", "beacon.py"]', "CMD python beacon.py"))
    assert fails(0, dockerfile.replace("--start-period=10s ", ""))
    assert fails(1, "starting\nstarting\n")
    assert fails(1, "starting\nunhealthy\n")
    assert fails(2, stopped.replace("beacon-exec Exited (0)", "beacon-exec Exited (137)"))
    assert fails(2, stopped.replace("beacon-shell Exited (137)", "beacon-shell Exited (0)"))
    assert fails(2, stopped.replace("beacon: SIGTERM received, signing off\n", ""))


def test_module_05s_learner_writes_the_handler_before_the_shell_form_build():
    """The setup leaves SIGTERM unhandled, and the task has the learner add the handler before
    building the shell-form image, so its 10-second stop is the shell's doing, not a missing
    handler's. Box 3's log line can only come from the learner's handler."""
    module = _module("health-and-stopping")
    setup, task = module.lab.setup, module.lab.task
    assert "CMD python beacon.py" in setup and "/healthz" in setup and "import signal" in setup
    assert "signal.signal" not in setup and "SIGTERM" not in setup and "docker build" not in setup
    assert task.index("beacon: SIGTERM received, signing off") < task.index("docker build -t bay-beacon:shell")
    assert "#" not in setup  # a pasted setup has no comments for zsh to trip on (#429)
    said = " ".join(m.text for m in module.comms.lab_done)
    assert "EXIT 0" in said and "EXIT 137" in said
