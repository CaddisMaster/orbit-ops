---
# A lab (#506), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 (runc) with the containerd image store, on python:3.14.10-slim and alpine:3.24
# (2026-12-08). Docker's default capability set is 14 (CapEff 00000000a80425fb, decoded with capsh);
# the kernel had 41 (cap_last_cap 40). Checks read the errors and the flags, never a number that
# could differ between engines.
title: Locked down at run time
minutes: 20
story: |
  **Mission log, day 69.** The scanner runs as its own user now, and the inspector still isn't
  satisfied: a user can be fooled, and a process can be taken over. "Before it goes near the hold,"
  says Okafor, "I want it unable to write anywhere but its scratch space, holding no powers it doesn't
  use, and boxed in on memory and processes. Lock it down when it runs."
quiz:
  - type: choice
    q: "The relay's container fails like this when run with `--read-only`. What's the fix?"
    code: |-
      $ docker run --rm --read-only bay-relay
      OSError: [Errno 30] Read-only file system: '/var/cache/relay/queue.db'
    options:
      - "Drop `--read-only`: the relay needs a writable filesystem"
      - "Add `--cap-add ALL`, so the relay may write"
      - "Run it as root with `--user root`"
      - "Keep `--read-only` and give the relay a writable folder where it writes, `--tmpfs /var/cache/relay`, or a volume if the queue must survive"
    answer: 3
    explain: >-
      Read-only is the default you want; the error names the one place it writes, so make only that
      writable. A tmpfs is empty at each start and gone at the end; data that must outlive the
      container goes in a volume (Unit 2.2 module 06). None of Docker's capabilities makes a read-only
      filesystem writable, and root can't write it either.
  - type: choice
    q: "As root, with `--cap-drop ALL`, `chown scanner /app/scan.py` prints `Operation not permitted`. Why?"
    options:
      - "The filesystem is read-only"
      - "Changing a file's owner needs the `CHOWN` capability, and every capability was dropped, so even root can't"
      - "`scanner` doesn't exist"
      - "`chown` needs `sudo` inside a container"
    answer: 1
    explain: >-
      Root's powers are split into capabilities, and with none left, root is refused anything that
      needs one. A read-only filesystem says `Read-only file system` instead, a missing user says
      `invalid user`, and there's no `sudo` in the image.
  - type: fill
    q: "Which `docker run` option lets a container start at most a fixed number of processes and threads?"
    answer: ["--pids-limit"]
    explain: >-
      `--pids-limit 50` caps processes and threads together. Past it, a new one can't start: `can't
      fork: Resource temporarily unavailable`. It stops a runaway loop starving the host.
  - type: choice
    q: "This course's `web` container drops every capability, but its `db` container doesn't. Why not?"
    options:
      - "Postgres's entrypoint starts as root and needs `CHOWN`, `SETUID` and others to fix the data folder's owner and switch to the `postgres` user"
      - "Databases need every capability to write to disk"
      - "Capabilities can only be dropped from one service per file"
      - "`db` isn't published, so it doesn't need hardening"
    answer: 0
    explain: >-
      Drop all and add back only what's used. Postgres's image needs a handful at start, so `db`
      keeps them and sets `no-new-privileges` instead; `web` runs as `appuser` on port 8000 and needs
      none.
  - type: choice
    q: "What does `--security-opt no-new-privileges` stop?"
    options:
      - "Any process in the container writing files"
      - "The container making network connections"
      - "A process gaining privileges by running a setuid program such as `su`, or any other way after it starts"
      - "Root logging in"
    answer: 2
    explain: >-
      A setuid program normally runs as its owner, root, whoever starts it. With no new privileges,
      the bit is ignored: nothing in the container can end up with more power than it started with.
cards:
  - id: read-only-plus-tmpfs
    section: "Writable only where it must be"
    front: "How do you run a container with a read-only filesystem, except an empty in-memory `/tmp`?"
    back: "`docker run --read-only --tmpfs /tmp IMAGE`"
    accept: ["docker run --read-only --tmpfs /tmp IMAGE", "--read-only --tmpfs /tmp"]
  - id: cap-drop-all
    section: "Capabilities"
    front: "What are capabilities, and how do you take them all away from a container?"
    back: "Root's powers, split into named pieces (`CHOWN`, `NET_BIND_SERVICE`, …). `--cap-drop ALL`; `--cap-add NAME` gives one back."
  - id: no-new-privileges
    section: "No new privileges"
    front: "Which `docker run` option stops a process gaining privileges through a setuid program?"
    back: "`--security-opt no-new-privileges`"
    accept: ["--security-opt no-new-privileges"]
  - id: limits
    section: "Limits"
    front: "Which two `docker run` options cap a container's memory and its number of processes?"
    back: "`--memory 128m` (over it: killed, exit 137) and `--pids-limit 50` (over it: `can't fork`)."
lab:
  from: okafor
  task: |-
    Lock the scanner down when it runs. On Windows, use Git Bash with `export MSYS_NO_PATHCONV=1`
    (Unit 2.2, module 01).

    1. Run the setup below. It makes `~/meridian/bay-locked` with the scanner's `scan.py` and a
       `Dockerfile` that runs it as `scanner` (module 03), and builds the image `bay-locked`. Stay in
       that folder. `scan.py` writes its working list to `/tmp/scan-work.txt`, then reports.
    2. Run it read-only: `docker run --rm --read-only bay-locked`. It fails. Paste the last line it
       prints in the first box.
    3. Give it a writable `/tmp` and nothing else: run it with `--read-only` and `--tmpfs /tmp`. Then
       run the same, with `touch /app/note` after the image name. Paste what both print in the second
       box.
    4. Now capabilities. The image runs as `scanner`, who has none in effect anyway (*Capabilities*),
       so these two run as root to see the difference. Run them, and paste what they print in the
       third box:
       1. `docker run --rm --user root bay-locked sh -c 'chown scanner /app/scan.py && echo "chown: allowed"'`
       2. `docker run --rm --user root --cap-drop ALL bay-locked sh -c 'chown scanner /app/scan.py && echo "chown: allowed"'`
    5. Run the scanner with everything at once: `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`,
       `--security-opt no-new-privileges`, `--memory 128m` and `--pids-limit 50`. Paste the command
       and what it printed in the last box.
    6. When the boxes pass, clean up: `docker rmi bay-locked`, then `cd ~ && rm -r ~/meridian/bay-locked`.
  setup: |-
    mkdir -p ~/meridian/bay-locked && cd ~/meridian/bay-locked
    printf 'from pathlib import Path\n\nwork = Path("/tmp/scan-work.txt")\nwork.write_text("C-321\\nC-322\\nC-324\\n")\ncrates = work.read_text().split()\nprint(f"scanner: {len(crates)} crates scanned, 0 alarms")\n' > scan.py
    printf 'FROM python:3.14.10-slim\nRUN useradd scanner\nWORKDIR /app\nCOPY scan.py .\nUSER scanner\nCMD ["python", "scan.py"]\n' > Dockerfile
    docker build -q -t bay-locked .
  boxes:
    - prompt: "The last line the read-only run printed."
      checks:
        - {regex: "Read-only file system: '/tmp/scan-work\\.txt'", says: "The scanner can't write its scratch file", hint: "Was it --read-only with nothing else, and the last line of what it printed?"}
      example: |
        OSError: [Errno 30] Read-only file system: '/tmp/scan-work.txt'
    - prompt: "What the scanner printed with a tmpfs, and the `touch`."
      checks:
        - {regex: '^scanner: 3 crates scanned, 0 alarms\s*$', says: "With a tmpfs on /tmp, the scanner works", hint: "Was it --read-only --tmpfs /tmp, with no command after the image?"}
        - {regex: "/app/note'?:? ?(?:.*: )?Read-only file system", says: "and a write anywhere else is still refused", hint: "Was it touch /app/note, after the image name, with --read-only?"}
      example: |
        scanner: 3 crates scanned, 0 alarms
        touch: cannot touch '/app/note': Read-only file system
    - prompt: "What `chown` printed as root, with and without every capability."
      checks:
        - {regex: '^chown: allowed\s*$', says: "Root may chown with Docker's default capabilities", hint: "Was the first run without --cap-drop, as --user root?"}
        - {regex: "changing ownership of '/app/scan\\.py': Operation not permitted", says: "and not with every capability dropped", hint: "Was the second run --cap-drop ALL, as --user root?"}
      example: |
        chown: allowed
        chown: changing ownership of '/app/scan.py': Operation not permitted
    - prompt: "The fully locked-down command, and what it printed."
      checks:
        - {regex: '--read-only\b', says: "Read-only"}
        - {regex: '--tmpfs[ =]/tmp\b', says: "with a tmpfs on /tmp"}
        - {regex: '(?i)--cap-drop[ =]all\b', says: "Every capability dropped"}
        - {regex: '--security-opt[ =]["'']?no-new-privileges(?:[:=]true)?(?![\w:=-])', says: "No new privileges", hint: "Is it --security-opt no-new-privileges, not set to false?"}
        - {regex: '(?i)(?:--memory|-m)[ =]["'']?128mb?(?![\w])', says: "128 MB of memory at most", hint: "Is it --memory 128m?"}
        - {regex: '--pids-limit[ =]50\b', says: "50 processes at most"}
        - {regex: '^scanner: 3 crates scanned, 0 alarms\s*$', says: "and the scanner still works", hint: "Was the command pasted with what it printed under it?"}
      example: |
        $ docker run --rm --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 128m --pids-limit 50 bay-locked
        scanner: 3 crates scanned, 0 alarms
comms:
  open:
    - {from: meridian, text: "CARGO INSPECTION · ITEM 3 · bay-scanner AT RUN TIME: FILESYSTEM WRITABLE · CAPABILITIES: DOCKER DEFAULT · LIMITS: NONE"}
    - {from: okafor, text: "A user of its own was step one. If someone gets in, I want them to find nothing to write and nothing to use."}
  lab_done:
    - {from: meridian, text: "bay-scanner · FILESYSTEM: READ-ONLY, /tmp IN MEMORY · CAPABILITIES: 0 · NO NEW PRIVILEGES · MEMORY 128M · PIDS 50"}
    - {from: okafor, text: "Now it can scan the hold, and that's all it can do. It goes in."}
  complete:
    - {from: okafor, text: "Start from nothing, and give back only what the job uses. Then write down why each thing came back."}
---

## Read-only

**`docker run --read-only` makes the container's own filesystem read-only**: nothing in the image can
be changed or added to while it runs. **A write fails with `Read-only file system`** (Python: `OSError:
[Errno 30]`), naming the path, **even for root, and even where the user couldn't write anyway: the
read-only error comes first.** Volumes and bind mounts (Unit 2.2 module 06) stay writable, since
they aren't the container's own filesystem. It's the strongest answer to "a taken-over app rewrites
itself": nothing can.

## Writable only where it must be

Most programs write somewhere: `/tmp`, a cache, a lock file. **`--tmpfs PATH` mounts a tmpfs, an empty
folder held in memory, at `PATH`**: writable, empty at each start, and gone when the container stops. So
**`--read-only --tmpfs /tmp` leaves exactly one writable place.** To find what else a program needs,
run it read-only and read the error: it names the path. Data that must outlive the container goes in
a volume instead.

## Capabilities

**Root's powers are split into about 40 named capabilities**: `CHOWN` to change a file's owner,
`NET_BIND_SERVICE` to listen on a port below 1024, `KILL` to signal other users' processes, and so on.
**Docker gives a container 14 of them by default, `CHOWN` among them**, so root in an ordinary
container may `chown`. **`--cap-drop ALL` takes every one away, and
`--cap-add NAME` gives one back.** Without the one it needs, even root gets **`Operation not
permitted`**.

**A process that isn't root already has none in effect**, which is why module 03 came first.
Dropping them matters when something runs as root, and for setuid programs (the next section).

`/proc` isn't files on disk: the kernel makes it up as it's read, to describe running processes, and
`/proc/self/status` describes whichever process reads it. **Its `CapEff` line is the capabilities in
effect, as a hexadecimal number with one bit for each: Docker's 14 are `00000000a80425fb`, and all
zeros means none.** So `grep CapEff /proc/self/status` inside a container shows what it has. The ones apps add
back are few: `NET_BIND_SERVICE` for a port below 1024, and `CHOWN`, `SETUID` and `SETGID` for an
entrypoint that starts as root to fix ownership and then switches user.

## No new privileges

**A setuid program, shown with an `s` in `ls -l`'s permissions (`-rwsr-xr-x`), runs as its owner
whoever starts it**: that's how `passwd` lets a user change their own password in a file only root may
write. **`--security-opt
no-new-privileges` stops every process in the container gaining privileges that way**: the setuid bit
is ignored. **`/proc/self/status`'s `NoNewPrivs` line shows it: `0` off, `1` on.**

## Limits

| Option | Caps | Past it |
|---|---|---|
| **`--memory 128m`** (`-m`) | **memory** | **the container is killed: exit 137, `OOMKilled` (Unit 2.2 module 09)**, once it has also used as much swap again, Docker's default |
| **`--pids-limit 50`** | **processes and threads, together** | **a new one can't start: `can't fork: Resource temporarily unavailable`** |

A thread is a second line of work inside one process; the limit counts both. Limits protect
everything else on the machine from one container's bug: a leak or a runaway loop stops at its own
fence.

**On the real station:** this course's `docker-compose.yml` runs `web` with all of it: a read-only
filesystem with `/tmp` as a tmpfs, every capability dropped, `no-new-privileges`, 256 MB of memory
and 100 pids, since the app's threads count too. The release's smoke test runs the image with the
same flags, bar the memory limit, so a release that can't live with them fails before production. `db` keeps its capabilities:
Postgres's entrypoint starts as root and needs `CHOWN`, `SETUID` and others to fix its data folder
and switch user, so it drops none and gets `no-new-privileges`.

## Try it

```bash
docker run --rm alpine:3.24 grep -E 'CapEff|NoNewPrivs' /proc/self/status
docker run --rm --cap-drop ALL --security-opt no-new-privileges alpine:3.24 grep -E 'CapEff|NoNewPrivs' /proc/self/status
docker run --rm --cap-drop ALL --cap-add CHOWN alpine:3.24 sh -c 'touch /tmp/f && chown nobody /tmp/f && echo "chown: allowed"'
docker run --rm --read-only --tmpfs /tmp alpine:3.24 sh -c 'touch /tmp/ok && echo "/tmp: writable" && touch /etc/nope'
docker run --rm --pids-limit 5 alpine:3.24 sh -c 'for i in 1 2 3 4 5 6; do sleep 2 & done; wait'
docker run --rm python:3.14.10-slim ls -l /usr/bin/su
```

In `grep -E`, `|` means *or*: `'CapEff|NoNewPrivs'` matches lines with either word. The first prints
`CapEff: 00000000a80425fb`, Docker's default set, and `NoNewPrivs: 0`; the second, all zeros and `1`.
With every capability dropped and `CHOWN` given back, `chown` works: `chown: allowed`. The read-only run prints `/tmp: writable`, then `touch: /etc/nope: Read-only file
system`. The pids line starts six `sleep`s in the background (`&`, Unit 1.1 module 06), and `wait`
holds `sh` until they finish, so the container doesn't end at once. `sh` and six `sleep`s are more
than five, so one can't start: `can't fork: Resource temporarily unavailable`. `su` shows `-rwsr-xr-x`: setuid root.
