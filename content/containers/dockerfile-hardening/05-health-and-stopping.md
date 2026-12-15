---
# A lab (#507), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 (runc, containerd image store) on python:3.14.10-slim (dash 0.5.12 as /bin/sh)
# and alpine:3.24 (2026-12-15). Shell form and exec form without a handler both stopped in 10.1 s
# (137); exec form with a handler, and --init, in under 0.1 s (0 and 143). During the start period
# Docker 25+ probes every 5 s (--start-interval), so the beacon turned healthy at about 11 s; older
# engines probe at --interval. Checks read the health words and the exit codes, never a time.
title: Health and stopping
minutes: 20
story: |
  **Mission log, day 70.** The bay's docking beacon tells the tugs when the bay will take them, and
  twice this week it said "open" while it was hung. Stopping it is worse: every restart, it hangs
  for ten seconds and is killed mid-sentence. "Make it say when it's actually working," says
  Okafor, "and make it stop when it's asked to."
quiz:
  - type: choice
    q: "The relay's image has this Dockerfile, and `relay.py` sets up no signal handling. `docker stop relay` takes 10 seconds, and the container shows `Exited (137)`. Why, and what's a fix?"
    code: |-
      FROM python:3.14.10-slim
      WORKDIR /app
      COPY relay.py .
      CMD ["python", "relay.py"]
    lang: dockerfile
    options:
      - "The `CMD` is in shell form: put it in a list"
      - "10 seconds is how long any program takes to stop: lower it with `-t 1`"
      - "Python is process 1 and has no SIGTERM handler, so it ignores the SIGTERM: add a handler with `signal.signal`, or run it with `--init`"
      - "`python-slim` images can't receive signals: use the full `python` image"
    answer: 2
    explain: >-
      The `CMD` is already exec form, so Python is process 1, and process 1 ignores SIGTERM unless it
      has a handler. A handler lets it finish and exit at once with its own status; `--init` makes
      `docker-init` process 1, and Python, its child, is then ended by SIGTERM's default (exit 143).
      `-t 1` only shortens the wait before the SIGKILL.
  - type: choice
    q: "`docker ps` shows the beacon as `Up 3 minutes (unhealthy)`. What has Docker done about it?"
    options:
      - "Restarted it, as `unhealthy` triggers the restart policy"
      - "Nothing: it's still running, marked unhealthy, for whatever is watching to act on"
      - "Stopped it with SIGTERM"
      - "Removed it, and kept its logs"
    answer: 1
    explain: >-
      Plain Docker only records the status. Compose can wait for `healthy` before starting what depends
      on a container, and an orchestrator acts on its own checks, but nothing restarts it for being
      unhealthy.
  - type: multi
    q: "The beacon must stop at once on `docker stop`. Which of these do?"
    options:
      - "`CMD [\"python\", \"beacon.py\"]`, with a SIGTERM handler in `beacon.py`"
      - "`CMD python beacon.py`, with a SIGTERM handler in `beacon.py`"
      - "`CMD [\"python\", \"beacon.py\"]` with no handler, run with `docker run --init`"
      - "`CMD [\"python\", \"beacon.py\"]` with no handler"
    answer: [0, 2]
    explain: >-
      In shell form process 1 is `/bin/sh`, which ignores the SIGTERM and doesn't pass it on, so the
      handler never runs. Exec form with no handler leaves Python as a process 1 that ignores it. With
      a handler, or with `--init` passing the signal to Python as an ordinary child, it ends at once.
  - type: fill
    q: "Which `HEALTHCHECK` option gives a slow-starting program time to warm up, so its failures in that time don't count?"
    answer: ["--start-period", "start-period", "--start-period=20s", "--start-period 20s"]
    explain: >-
      `--start-period=20s`: failures in it don't count towards `--retries`, and the first check that
      passes ends it. Without one, three failures while it warms up would mark it unhealthy.
cards:
  - id: healthcheck-exit-status
    section: "A healthcheck"
    front: "What must a `HEALTHCHECK`'s test do to count as a pass, and when is the container `unhealthy`?"
    back: "Exit 0; anything else is a failure. `--retries` failures in a row (3 by default) make it `unhealthy`."
  - id: health-status
    section: "Health in `docker ps` and `docker inspect`"
    front: "How do you print a container's health status alone, and what can it be?"
    back: "`docker inspect --format '{{.State.Health.Status}}' NAME`: `starting`, `healthy` or `unhealthy`."
  - id: shell-form-stop
    section: "Who gets the SIGTERM"
    front: "Why does `docker stop` take 10 seconds on a shell-form `CMD`, even when the program handles SIGTERM?"
    back: "Process 1 is `/bin/sh`, which ignores the SIGTERM and doesn't pass it on. The program never hears it, and SIGKILL ends it after 10 s: exit 137."
  - id: sigterm-in-python
    section: "Handling SIGTERM in Python"
    front: "How does a Python program handle SIGTERM?"
    back: "`signal.signal(signal.SIGTERM, handler)`, where `handler(signum, frame)` tidies up and calls `sys.exit(0)`."
  - id: docker-init
    section: "`--init`"
    front: "What does `docker run --init` do?"
    back: "Runs `docker-init` as process 1, which starts your command as its child and passes signals on. SIGTERM's default then ends a program with no handler: exit 143."
lab:
  from: okafor
  task: |-
    Give the beacon a healthcheck, and make it stop when asked. On Windows, use Git Bash with
    `export MSYS_NO_PATHCONV=1` (Unit 2.2, module 01).

    1. Run the setup below. It makes `~/meridian/bay-beacon` with `beacon.py`, which warms up for 5
       seconds, then answers `/healthz` on port 8080, and a `Dockerfile` that runs it in shell form.
       Stay in that folder. `beacon.py` imports `signal` and `sys`, but doesn't handle SIGTERM yet.
    2. Edit `beacon.py`: add a SIGTERM handler, a function that prints
       `beacon: SIGTERM received, signing off` and exits with status 0, and register it with
       `signal.signal`, above the `print("beacon: warming up", …)` line. Then build the image as it
       is, in shell form: `docker build -t bay-beacon:shell .`
    3. Run it with `docker run -d --name beacon-shell bay-beacon:shell`, then stop it with
       `time docker stop beacon-shell`. It has a handler now: see whether it helped.
    4. Edit the `Dockerfile`: add a `HEALTHCHECK` that requests `http://127.0.0.1:8080/healthz` every
       2 seconds, with a start period of 10 seconds, and put the `CMD` in exec form. Build it with
       `docker build -t bay-beacon:exec .`, and paste the `Dockerfile` in the first box.
    5. Run it with `docker run -d --name beacon-exec bay-beacon:exec`, and straight away run
       `docker inspect --format '{{.State.Health.Status}}' beacon-exec`. Wait 15 seconds, and run the
       `docker inspect` again. Paste both lines it printed in the second box.
    6. Stop it with `time docker stop beacon-exec`, and compare the time with step 3's. Then run
       `docker logs beacon-exec` and `docker ps -a --filter name=beacon --format '{{.Names}} {{.Status}}'`,
       and paste what those two printed in the last box.
    7. When the boxes pass, clean up: `docker rm beacon-shell beacon-exec`, then
       `docker rmi bay-beacon:shell bay-beacon:exec`, then `cd ~ && rm -r ~/meridian/bay-beacon`.
  setup: |-
    mkdir -p ~/meridian/bay-beacon && cd ~/meridian/bay-beacon
    cat > beacon.py <<'PY'
    import signal
    import sys
    import time
    from http.server import BaseHTTPRequestHandler, HTTPServer


    class Beacon(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/healthz":
                self.send_response(200)
            else:
                self.send_response(404)
            self.end_headers()

        def log_message(self, *args):
            pass


    print("beacon: warming up", flush=True)
    time.sleep(5)
    print("beacon: answering on port 8080", flush=True)
    HTTPServer(("0.0.0.0", 8080), Beacon).serve_forever()
    PY
    printf 'FROM python:3.14.10-slim\nWORKDIR /app\nCOPY beacon.py .\nCMD python beacon.py\n' > Dockerfile
  boxes:
    - prompt: "Your `Dockerfile`, with the healthcheck and the exec-form `CMD`."
      checks:
        - {regex: '(?im)^\s*HEALTHCHECK\b', says: "A HEALTHCHECK instruction"}
        - {regex: '(?:127\.0\.0\.1|localhost):8080/healthz\b', says: "that requests the beacon's /healthz on port 8080", hint: "Is the address http://127.0.0.1:8080/healthz, inside the container?"}
        - {regex: '--interval[ =]2s\b', says: "every 2 seconds", hint: "Is the option before the healthcheck's CMD, with its unit on the number?"}
        - {regex: '--start-period[ =]10s\b', says: "with a 10-second start period", hint: "Is the option before the healthcheck's CMD, with its unit on the number?"}
        - {regex: '(?m)^CMD\s*\[\s*"python3?"\s*,\s*"(?:/app/)?beacon\.py"\s*\]\s*$', says: "The beacon's CMD in exec form", hint: "Exec form is a list in square brackets, each word in double quotes."}
        - {not_contains: "CMD python beacon.py", says: "and no shell-form CMD left"}
      example: |
        FROM python:3.14.10-slim
        WORKDIR /app
        COPY beacon.py .
        HEALTHCHECK --interval=2s --start-period=10s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=1)"]
        CMD ["python", "beacon.py"]
    - prompt: "The two lines `docker inspect` printed: straight away, and 15 seconds later."
      checks:
        - {regex: '^starting\s*$', says: "starting, while the beacon warms up", hint: "Was the first docker inspect run straight after docker run?"}
        - {regex: '^healthy\s*$', says: "then healthy, once a check passed", hint: "Did you wait 15 seconds? If it says unhealthy, docker inspect --format '{{json .State.Health}}' beacon-exec shows each check's output."}
      example: |
        starting
        healthy
    - prompt: "What `docker logs` and `docker ps -a` printed."
      checks:
        - {contains: "beacon: SIGTERM received, signing off", says: "The exec-form beacon heard the SIGTERM", hint: "Does the handler print exactly that line, and is signal.signal run before the beacon starts serving?"}
        - {regex: '^beacon-exec Exited \(0\)', says: "and exited with its own status, 0", hint: "Was beacon-exec built from the exec-form Dockerfile?"}
        - {regex: '^beacon-shell Exited \(137\)', says: "The shell-form beacon was killed after the wait: 128 + 9", hint: "Is beacon-shell still there? It's removed only in step 7."}
      example: |
        beacon: warming up
        beacon: answering on port 8080
        beacon: SIGTERM received, signing off
        beacon-exec Exited (0) Less than a second ago
        beacon-shell Exited (137) 15 seconds ago
comms:
  open:
    - {from: meridian, text: "CARGO INSPECTION · ITEM 4 · bay-beacon: HEALTH UNKNOWN · STOP: 10 s, THEN KILLED"}
    - {from: okafor, text: "A beacon that says \"open\" while it's hung is worse than no beacon. Fix how it reports, and how it stops."}
  lab_done:
    - {from: meridian, text: "bay-beacon:exec · HEALTH: healthy · STOP: SIGTERM, EXIT 0 · bay-beacon:shell: KILLED, EXIT 137"}
    - {from: okafor, text: "Asked once, and it signs off. The tugs can trust it again."}
  complete:
    - {from: okafor, text: "Running isn't working, and killed isn't stopped. Check the first and handle the second."}
---

## A healthcheck

**A running container isn't necessarily a working one**: the program can be up and stuck, or still
warming up, and `docker ps` says `Up` either way. **`HEALTHCHECK` in a Dockerfile gives the image a
test that Docker runs inside the container, again and again: exit status 0 is a pass, anything else a
failure.** A web service's test is usually a request to an address that answers only when the app is
ready, often `/healthz`:

```dockerfile
HEALTHCHECK --interval=30s --start-period=20s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9000/status', timeout=2)"]
```

**`urllib.request.urlopen(URL)` raises an error when nothing answers or the answer is an error
status**, so `python -c` exits 1 then, and 0 on a good reply. The `python` slim images have no
`curl`, so Python makes the request. **The options come before `CMD`, and this `CMD` is the test, not
the container's command**; either form works for it. **`127.0.0.1` in the test is the container
itself**, since the test runs inside it: the port the program listens on there, not one published with
`-p`.

| Option | Default | Means |
|---|---|---|
| **`--interval`** | 30s | **time between checks** |
| `--timeout` | 30s | a check that takes longer fails |
| **`--start-period`** | 0s | **warm-up: failures in it don't count, and the first pass ends it** |
| **`--retries`** | 3 | **failures in a row before `unhealthy`** |

During the start period, Docker 25 and later check every 5 seconds whatever `--interval` says, so a
first pass can take a few seconds longer than you'd expect. **`docker run --health-cmd "TEST"
--health-interval 2s` sets one at run time**, replacing the image's, and **each option in the table
has a run-time twin with `--health-` in front**: `--health-timeout`, `--health-start-period`,
`--health-retries`.

## Health in `docker ps` and `docker inspect`

**The status is `starting` until a check passes, `healthy` once one does, and `unhealthy` after
`--retries` failures in a row.** **`docker ps` adds it to STATUS: `Up 9 seconds (health: starting)`,
`Up 2 minutes (healthy)`, `Up 18 seconds (unhealthy)`.** **`docker inspect --format
'{{.State.Health.Status}}' NAME` prints the word alone**, and `'{{json .State.Health}}'` prints the
last few checks, with what each printed: that's where to look when one fails.

**Docker itself doesn't restart an unhealthy container**: it stays running, marked. The status is
for whatever's watching: Compose can hold a service back until another is `healthy`, and Kubernetes,
in Fleet Command, has checks of its own that do restart.

**`--filter name=beacon` matches any container whose name contains `beacon`**, so `docker ps -a
--filter name=beacon` lists `beacon-shell` and `beacon-exec` together.

## Who gets the SIGTERM

`docker stop` sends SIGTERM to process 1, waits 10 seconds, then sends SIGKILL, and **process 1
ignores SIGTERM unless it has set up a handler** (Unit 2.2 module 03). So the `CMD`'s form decides who
hears it:

| `CMD` | Process 1 | On `docker stop` |
|---|---|---|
| `python beacon.py` (shell form) | `/bin/sh -c python beacon.py` | **`sh` ignores the SIGTERM and doesn't pass it on; 10 s, SIGKILL, exit 137, even if Python handles SIGTERM** |
| `["python", "beacon.py"]`, no handler | `python beacon.py` | **ignored, as process 1: 10 s, exit 137** |
| `["python", "beacon.py"]`, with a handler | `python beacon.py` | **the handler runs, and it exits at once with its own status** |

Killed is not stopped: a SIGKILL leaves a half-written file or a request cut off.

**Exec form is the `CMD` written as a list, `CMD ["python", "beacon.py"]`** (Unit 2.2 module 07).
The shell's own `exec` is a different thing with a similar name, and **a `CMD` that uses it is still
shell form**: in a shell-form `CMD` or a start-up script, `exec` before the last command replaces the
shell with the program, so `CMD exec python beacon.py` does make Python process 1. When you write the
`CMD` yourself, write the list.

**`time` before a command prints how long it took** once it ends: bash, Git Bash included, prints a
`real` line, and zsh one line ending in the seconds and `total`. `time docker stop NAME` shows the
10-second wait plainly.

## Handling SIGTERM in Python

Python catches Ctrl-C's SIGINT for you: it raises `KeyboardInterrupt`, the error you see when
Ctrl-C stops a script. It doesn't catch SIGTERM. **`signal.signal(signal.SIGTERM, shut_down)`, after
`import signal`, makes Python call the function `shut_down` when a SIGTERM arrives.** **The function
takes two arguments, the signal's number and where the program was**, which most handlers ignore,
and **it must be defined above the `signal.signal` line that names it**. For the relay, at the start
of `relay.py`:

```python
import signal
import sys


def shut_down(signum, frame):
    print("relay: closing the queue", flush=True)
    sys.exit(0)


signal.signal(signal.SIGTERM, shut_down)
```

**`sys.exit(0)` in the handler ends the program with status 0**, and `with` blocks still close their
files on the way out. Register it before the program settles into its work (a loop, or a server's
`serve_forever()`), since a line after that never runs.

## `--init`

**`docker run --init` runs a tiny program, `docker-init`, as process 1, which starts your command as
its child and passes signals on to it.** Your program isn't process 1 any more, so **a SIGTERM it
neither catches nor ignores ends it at once, even with no handler: exit 143, 128 + 15**, the rule from
Unit 1.1, *Processes and signals*. It's the fix for a program you can't change.

**On the real station:** this course's image runs `CMD ["uvicorn", …]` in exec form, and uvicorn
handles SIGTERM itself, finishing the requests in hand, so a release stops the old `web` promptly. Its
`docker-compose.yml` gives `web` a healthcheck of this shape, Python's `urllib` against `/healthz`,
and starts `web` only once `db`'s own check, `pg_isready`, says `healthy`.

## Try it

On Windows, run it in Git Bash with `export MSYS_NO_PATHCONV=1` first (Unit 2.2, module 01), or
`rm /tmp/ready` is handed a Windows path.

```bash
docker run -d --name try-health --health-cmd "test -f /tmp/ready" --health-interval 2s --health-retries 2 alpine:3.24 sh -c "sleep 4; touch /tmp/ready; sleep 600"
docker inspect --format '{{.State.Health.Status}}' try-health
sleep 12
docker inspect --format '{{.State.Health.Status}}' try-health
docker exec try-health rm /tmp/ready
sleep 10
docker ps --filter name=try-health --format '{{.Names}} {{.Status}}'
time docker stop try-health
docker run -d --name try-sleep alpine:3.24 sleep 600
time docker stop try-sleep
docker run -d --init --name try-init alpine:3.24 sleep 600
time docker stop try-init
docker ps -a --filter name=try- --format '{{.Names}} {{.Status}}'
docker rm try-health try-sleep try-init
```

`test -f FILE` exits 0 if the file is there, so the container is `starting`, then `healthy` once
`/tmp/ready` appears. Remove the file and two failed checks later `docker ps` shows `(unhealthy)`, still
`Up`. Stopping it takes 10 seconds: by then process 1 is `sleep 600`, since Alpine's `sh` runs its last
command in its own place (Debian's doesn't), and `sleep` has no handler. So does `sleep` on its own;
with `--init` it stops at once. The last listing shows `Exited (143)` for `try-init` and `Exited (137)`
for the other two.
