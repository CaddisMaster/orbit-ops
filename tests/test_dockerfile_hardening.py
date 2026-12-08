"""Unit 2.3, Dockerfile hardening & multi-stage builds: what each module has to hold, beyond the
rules every module meets. Every module is a lab (#502), like Unit 2.2's: the learner pastes what
their own Docker printed, and these tests hold the checks to what any engine prints."""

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
