---
# A lab (#505), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 with BuildKit and the containerd image store, on python:3.14.10-slim and alpine:3.24
# (2026-12-08). Clue 3 of the manifest thread (docs/story.md) is in lab_done: the lab finds it, so it
# never goes in complete (#422). The setup always rebuilds the bay's two fabricator images from Unit
# 2.2 module 02's base64 lines (tests/test_dockerfile_hardening.py holds them equal, #502), so a
# learner whose 09-28 image predates #502 gets the one that runs as fab.
title: Not as root
minutes: 20
story: |
  **Mission log, day 68.** Second on the inspector's list: the bay's images run as root. The hold
  scanner does, and nobody can say why it needs to. "It reads a hold and writes a report," says
  Okafor. "Give it a user that can do that and nothing else. Then check every image we run."
quiz:
  - type: choice
    q: "This build fails at the last `RUN` with `Permission denied`. Why, and what fixes it?"
    code: |-
      FROM python:3.14.10-slim
      RUN useradd relay
      USER relay
      WORKDIR /srv
      RUN apt-get update && apt-get install -y --no-install-recommends curl
    lang: dockerfile
    options:
      - "`useradd` needs `--create-home` before `apt-get` can run"
      - "`apt-get` doesn't work in a `python` image"
      - "`USER relay` makes every later `RUN` run as `relay`, who can't install packages: install as root first, and put `USER` after"
      - "`WORKDIR` after `USER` is not allowed"
    answer: 2
    explain: >-
      `USER` changes who runs everything after it, `RUN` included. Installing needs root, so the
      installs go above `USER`, and `USER` goes as late as it can, just before `CMD`.
  - type: choice
    q: "`docker image inspect relay --format '{{.Config.User}}'` prints an empty line. Who does a container from `relay` run as?"
    options:
      - "root, uid 0, unless `docker run --user` says otherwise"
      - "Nobody: the container can't start without a user"
      - "The user who ran `docker run`"
      - "A random unprivileged user, picked by Docker"
    answer: 0
    explain: >-
      An image with no `USER` runs as root, and that's most images. The empty line is the image
      saying nothing, and nothing means root. Your own username on the host doesn't come into it.
  - type: choice
    q: "The scanner runs as `scanner` now and crashes with `PermissionError: … 'data'`, making `/app/data`. What's the right fix?"
    options:
      - "`RUN chmod -R 777 /app`, so every user can write there"
      - "Take `USER scanner` back out"
      - "`COPY --chown=scanner:scanner . .`, so the scanner owns its code too"
      - "`RUN mkdir /app/data && chown scanner:scanner /app/data` before `USER`, so it owns only the folder it writes"
    answer: 3
    explain: >-
      Give the user exactly what it writes, and nothing more. `777` lets every user and process
      write there; root undoes the point of the change; owning its own code lets a compromised app
      rewrite itself.
  - type: fill
    q: "Which `docker run` option runs a container as a user you name, whatever the image's `USER` says?"
    answer: ["--user", "-u"]
    explain: >-
      `docker run --user NAME_OR_UID IMAGE` (or `-u`). Unit 2.2 module 06 used it as
      `--user "$(id -u):$(id -g)"` so files written to a bind mount were yours.
  - type: choice
    q: "This course's image runs as `appuser`, but root owns everything under `/app`. Why not give `appuser` its own code?"
    options:
      - "Root-owned files load faster"
      - "So a process that gets taken over can read the code but can't change it"
      - "`appuser` has no home folder, so it can't own files"
      - "Docker refuses to run code owned by the user running it"
    answer: 1
    explain: >-
      The app only reads its code. If someone ever got the app to run their commands, root-owned code
      means they can't plant a change in it. Writable is something to give out one folder at a time.
cards:
  - id: no-user-means-root
    section: "Root unless told otherwise"
    front: "`docker image inspect IMAGE --format '{{.Config.User}}'` prints nothing. Who does it run as?"
    back: "root, uid 0: an image with no `USER` runs as root unless `docker run --user` says otherwise."
  - id: useradd-then-user
    section: "A user of its own"
    front: "How does a Debian-based Dockerfile give an image a user of its own?"
    back: "`RUN useradd NAME` (Alpine: `adduser -D NAME`), then `USER NAME` after the installs, near the end."
  - id: own-only-what-it-writes
    section: "What the user can write"
    front: "The app's user can't write `/app/reports`. What's the fix in the image?"
    back: "Make the folder and `chown` it to the user, after `useradd` and before `USER`. Leave the code root's, and never `chmod 777`."
  - id: run-as-user
    section: "Choosing at run time"
    front: "How do you run a container as uid 1234, whatever the image's `USER` says?"
    back: "`docker run --user 1234 IMAGE` (or `-u 1234`)."
    accept: ["docker run --user 1234", "docker run -u 1234"]
lab:
  from: okafor
  task: |-
    Give the hold scanner a user of its own, then check who the bay's fabricator images run as.

    1. Run the setup below. It makes `~/meridian/bay-scanner` with the scanner's `scan.py` and a
       `Dockerfile`, and rebuilds the bay's two fabricator images from Unit 2.2 module 02, printing
       two `sha256:` lines. Stay in that folder. `scan.py` prints who it runs as, then writes its
       report to `reports/hold.txt`, making the `reports` folder if it's missing.
    2. Build it as `bay-scanner:root`, run it with `docker run --rm bay-scanner:root`, and paste what it
       prints in the first box.
    3. In `nano` or any editor, add two lines to the `Dockerfile`, after `COPY` and before `CMD`:
       `RUN useradd scanner`, then `USER scanner`. Build it as `bay-scanner:user` and run it. It
       should fail with `PermissionError: [Errno 13] Permission denied: 'reports'`: that's the
       problem *What the user can write* is about.
    4. Fix it in the image: in a `RUN` between `RUN useradd scanner` and `USER scanner` (or joined to
       the `useradd` line with `&&`), make the `reports` folder and give it to `scanner` with `chown`,
       leaving everything else root's. Build `bay-scanner:user` again, and
       paste the whole `Dockerfile` in the second box.
    5. Run `docker run --rm bay-scanner:user`, then `docker run --rm bay-scanner:user ls -l`, and paste
       what both print in the third box.
    6. Now the bay's images. Run these four, and paste what they print in the last box:
       1. `docker image inspect meridian/fabricator:2026-09-28 --format 'user={{.Config.User}}'`
       2. `docker image inspect meridian/fabricator:stable --format 'user={{.Config.User}}'`
       3. `docker run --rm meridian/fabricator:2026-09-28 id`
       4. `docker run --rm meridian/fabricator:stable id`
    7. When the boxes pass, clean up: `docker rmi bay-scanner:root bay-scanner:user`, then
       `cd ~ && rm -r ~/meridian/bay-scanner`. Leave the fabricator images where they are: they're
       evidence.
  setup: |-
    mkdir -p ~/meridian/bay-scanner && cd ~/meridian/bay-scanner
    printf 'import os\nimport pwd\nfrom pathlib import Path\n\nme = pwd.getpwuid(os.getuid()).pw_name\nprint(f"scanner: running as {me}, uid {os.getuid()}")\nPath("reports").mkdir(exist_ok=True)\nPath("reports/hold.txt").write_text("hold scan: 4 crates, 0 alarms\\n")\nprint("scanner: report written to reports/hold.txt")\n' > scan.py
    printf 'FROM python:3.14.10-slim\nWORKDIR /app\nCOPY scan.py .\nCMD ["python", "scan.py"]\n' > Dockerfile
    echo 'RlJPTSBhbHBpbmU6My4yNApMQUJFTCBvcmcub3BlbmNvbnRhaW5lcnMuaW1hZ2UudGl0bGU9ImZhYnJpY2F0b3IiIG9yZy5vcGVuY29udGFpbmVycy5pbWFnZS5jcmVhdGVkPSIyMDI2LTA5LTI4VDA3OjEyOjAwWiIgb3JnLm9wZW5jb250YWluZXJzLmltYWdlLmF1dGhvcnM9ImZhYnJpY2F0aW9uIGJheSIKUlVOIGFkZHVzZXIgLUQgZmFiClVTRVIgZmFiCkNNRCBbImVjaG8iLCAiZmFicmljYXRvcjogcmVhZHkiXQo=' | base64 --decode | docker build -q -t meridian/fabricator:2026-09-28 -
    echo 'RlJPTSBhbHBpbmU6My4yNApMQUJFTCBvcmcub3BlbmNvbnRhaW5lcnMuaW1hZ2UudGl0bGU9ImZhYnJpY2F0b3IiIG9yZy5vcGVuY29udGFpbmVycy5pbWFnZS5jcmVhdGVkPSIyMDI2LTA5LTMwVDAzOjQ3OjAwWiIgb3JnLm9wZW5jb250YWluZXJzLmltYWdlLmF1dGhvcnM9ImRlcG90LXN5bmMiClJVTiBoZWFkIC1jIDQwOTYgL2Rldi91cmFuZG9tID4gL3Vzci9sb2NhbC9iaW4vc3luYy1hZ2VudCAmJiBjaG1vZCA3NTUgL3Vzci9sb2NhbC9iaW4vc3luYy1hZ2VudApDTUQgWyJlY2hvIiwgImZhYnJpY2F0b3I6IHJlYWR5Il0K' | base64 --decode | docker build -q -t meridian/fabricator:stable -
  boxes:
    - prompt: "What `bay-scanner:root` printed."
      checks:
        - {regex: '^scanner: running as root, uid 0\s*$', says: "The scanner runs as root", hint: "Was it bay-scanner:root, built from the setup's Dockerfile?"}
        - {contains: "scanner: report written to reports/hold.txt", says: "and writes its report"}
      example: |
        scanner: running as root, uid 0
        scanner: report written to reports/hold.txt
    - prompt: "The `Dockerfile`, with the scanner's user."
      checks:
        - {regex: '(?i)^RUN\b[^\n]*\buseradd\b[^\n]*\bscanner\b', says: "A user called scanner, made with useradd", hint: "Is there a RUN with useradd scanner?"}
        - {regex: '(?i)^RUN\b[^\n]*\bmkdir\b[^\n]*\breports\b', says: "The reports folder is made in the image", hint: "Is there a RUN with mkdir reports, above USER?"}
        - {regex: '(?i)\bchown\b[^\n]*\bscanner\b[^\n]*\breports\b', says: "and given to scanner with chown", hint: "chown takes the owner first, then the folder: chown scanner:scanner reports."}
        - {regex: '(?i)\bchown\b[^\n]*\breports\b[\s\S]*^USER\s+scanner\s*$', says: "USER scanner comes after the chown", hint: "Is USER scanner below the RUN that gives scanner the folder? After USER, a RUN can't chown."}
        - {not_contains: "777", says: "No chmod 777"}
        - {regex: '(?i)^CMD\s+\[\s*"python"\s*,\s*"scan\.py"\s*\]\s*$', says: "The CMD is the scanner's, as before"}
      example: |
        FROM python:3.14.10-slim
        WORKDIR /app
        COPY scan.py .
        RUN useradd scanner && mkdir reports && chown scanner:scanner reports
        USER scanner
        CMD ["python", "scan.py"]
    - prompt: "What `bay-scanner:user` printed, and its `ls -l`."
      checks:
        - {regex: '^scanner: running as scanner, uid [1-9]\d*\s*$', says: "The scanner runs as scanner, not root", hint: "Was bay-scanner:user rebuilt after the fix?"}
        - {contains: "scanner: report written to reports/hold.txt", says: "and can write its report", hint: "A PermissionError means scanner doesn't own reports yet. Was the folder made and chowned above USER?"}
        - {regex: '^d\S*\s+\d+\s+scanner\s+\S+\s[^\n]*\breports\s*$', says: "scanner owns the reports folder", hint: "Is the chown on reports, giving it to scanner?"}
        - {regex: '^-\S*\s+\d+\s+root\s+root\s[^\n]*\bscan\.py\s*$', says: "and root still owns the code", hint: "Was scan.py copied with --chown? The scanner only needs to read its code."}
      example: |
        scanner: running as scanner, uid 1000
        scanner: report written to reports/hold.txt
        total 8
        drwxr-xr-x 2 scanner scanner 4096 Dec  8 19:59 reports
        -rw-r--r-- 1 root    root     301 Dec  8 19:59 scan.py
    - prompt: "Who the bay's two fabricator images run as."
      checks:
        - {regex: '^user=fab\s*$', says: "The 2026-09-28 build's user, by inspect", hint: "Did the setup run? It rebuilds both images. Was it the 2026-09-28 tag first?"}
        - {regex: '^user=\s*$', says: "stable's user, by inspect", hint: "Was the second inspect on meridian/fabricator:stable, with user= before the {{.Config.User}}?"}
        - {regex: '^uid=\d+\(fab\)', says: "Who the 2026-09-28 build runs as, by id"}
        - {regex: '^uid=0\(root\)', says: "Who stable runs as, by id"}
      example: |
        user=fab
        user=
        uid=1000(fab) gid=1000(fab) groups=1000(fab)
        uid=0(root) gid=0(root) groups=0(root),0(root),1(bin),2(daemon),3(sys),4(adm),6(disk),10(wheel),11(floppy),20(dialout),26(tape),27(video)
comms:
  open:
    - {from: meridian, text: "CARGO INSPECTION · ITEM 2 · bay-scanner RUNS AS: root · REASON ON FILE: NONE"}
    - {from: okafor, text: "The scanner reads a hold and writes a report. Root is a lot of power for that."}
    - {from: okafor, text: "Give it a user. Then check who everything else in the bay runs as."}
  lab_done:
    - {from: meridian, text: "bay-scanner · RUNS AS: scanner · WRITES: reports/ ONLY · FABRICATOR 2026-09-28: USER fab · FABRICATOR stable: USER NONE → root"}
    - {from: okafor, text: "The bay built the fabricator to run as fab. The image that took its name on the thirtieth runs as root."}
    - {from: okafor, text: "So if anything ever runs `sync-agent`, it runs as root. That goes to the inquiry with the rest."}
    - {from: mission, text: "Added to the inquiry's file. Keep `stable` out of service."}
  complete:
    - {from: okafor, text: "Root isn't a default you keep. It's a permission you'd have to justify, and nothing in the bay can."}
---

## Root unless told otherwise

**A container runs as root, uid 0, unless the image sets a `USER` or `docker run --user` picks one.**
Most images don't set one. **`id` inside a container prints the user it runs as, and `whoami` just
the name.** **`docker image inspect IMAGE --format '{{.Config.User}}'` prints an image's user, and an
empty line means none: root.** Text outside the `{{ }}` prints as written, so `--format
'user={{.Config.User}}'` shows `user=` even when there's no user to print.

On Linux, root in a container is the same uid 0 as root on the host, fenced in by the container (on
Docker Desktop, the "host" is its Linux VM). What that means:

| If… | as root, it can… |
|---|---|
| the app is taken over | change anything in the container: install tools, rewrite the app |
| a folder is bind-mounted in | write files there that are root's on a Linux machine (Unit 2.2 module 06) |
| a flaw in the kernel or in Docker lets it out | be root on the host |

A user of its own doesn't fix bugs; it shrinks what one can do.

## A user of its own

**On Debian and Ubuntu images, `RUN useradd NAME` makes a user; on Alpine, `RUN adduser -D NAME`**
(`-D`: no password). **`USER NAME` then makes every instruction after it, `RUN` included, and every
container from the image, run as that user.** So installs go first, as root, and **`USER` goes as
late as it can, just before `CMD`**. In the `python:3.14.10-slim` and `alpine:3.24` images, the first
user made gets uid 1000, unless `-u` picks another. Debian's `useradd` makes no home folder unless
`--create-home` (`-m`) asks for one; Alpine's `adduser` makes one.

## What the user can write

**Files that `COPY` brings in, and folders that `WORKDIR` or a `RUN mkdir` makes, belong to root**:
`COPY`'s are root's wherever it sits, unless `--chown` says otherwise, and the folders are made
before `USER`. The new user can read them but not write them, so an app that
creates a folder or a file there fails with `PermissionError` or `Permission denied`.

**The fix goes in the image: make what the app writes, and give it to the user with `chown`,
before `USER`.** `chown OWNER:GROUP PATH` changes who owns a file or folder (Unit 1.1's
permissions), and `useradd` makes a group of the same name, so a user `relay` that writes to `spool`
gets `chown relay:relay spool`. **The user must exist before `chown` can give it anything, so that
`RUN` goes after `RUN useradd` and before `USER`.** **Above `USER`, a `RUN` already runs as root, so
there's no `sudo`**, and the `python` images don't have it.

| Do | Don't |
|---|---|
| `RUN mkdir spool && chown relay:relay spool` | `RUN chmod -R 777 /app`: every user and process can write there |
| leave the code root's: the app reads it, and can't change it | `COPY --chown=relay:relay . .` for the code: a taken-over app could rewrite itself |
| `COPY --chown=NAME:NAME FILE .` only for a file the app must change | run as root because it was easier |

## Choosing at run time

**`docker run --user NAME_OR_UID` (or `-u`) runs the container as that user, whatever the image's
`USER` says.** It takes a name from the image's `/etc/passwd`, or any number, with `:GID` for a group
too. A number with no name in the image runs, but `id` shows only the number, and a program that
looks its user's name up can fail.

**On the real station:** this course's image makes `appuser`, uid 10001, with `useradd`, copies the
code in as root, and sets `USER appuser` last. Nothing under `/app` is written while it runs, and CI
fails the build if `appuser` can write anything there.

## Try it

```bash
docker run --rm alpine:3.24 id
docker run --rm --user 1234 alpine:3.24 id
docker run --rm --user 1234 alpine:3.24 touch /made-by-1234
printf 'FROM alpine:3.24\nRUN adduser -D crew\nUSER crew\nWORKDIR /home/crew\nCMD ["sh", "-c", "id && touch mine && ls -l"]\n' | docker build -q -t try-user -
docker run --rm try-user
docker image inspect try-user --format '{{.Config.User}}'
docker rmi try-user
```

The first `id` is `uid=0(root)`. As `--user 1234`, it's `uid=1234 gid=0(root)`: no name, since
Alpine's `/etc/passwd` has none for 1234, and group 0 because none was given. That user can't write
`/`, so `touch` says `Permission denied`. `try-user` runs as `crew` (uid 1000), writes its own file
in its home folder, which `adduser` made and gave it, and `inspect` prints `crew`.
