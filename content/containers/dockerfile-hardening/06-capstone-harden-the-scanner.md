---
# A lab (#508), the unit's capstone, with ai_review, like Unit 2.2's. Every output quoted here is
# from a real run on Docker Engine 29.10.0 (runc, containerd store, arm64), 2026-12-15. It hardens
# both of Unit 2.2 module 10's images: the scan tool, and the hold's scanner as an image of its own
# (Sean's call, 2026-12-15: the tool runs once and exits, so a healthcheck and SIGTERM only mean
# something for the scanner). The setup always writes module 10's files fresh, in a new folder, and
# the scanner gains a /healthz route; the volume has a new name, so module 10's root-owned
# scan-records can't get in the way. Measured: the multi-stage tool is 227 MB against 224 MB for one
# slim stage, since the pins are pure Python and the venv brings its own pip; the lesson says so.
# The manifest thread's clue stays module 03's (docs/story.md).
title: "Capstone: harden the scanner"
minutes: 20
story: |
  **Mission log, day 71.** One item is left on the cargo inspector's list, and it's the bay's own
  scanner: the tool that read run 33, still as it was first built, and the hold scanner it asks,
  which still runs from a stock image with its script mounted in. "Everything we've done this week, on the two images we depend on," says Okafor. "Then
  the inspector signs the bay off."
quiz:
  - type: choice
    q: "The logger runs as `logger`, with a new volume on `/logs`, and fails like this. What's the fix?"
    code: |-
      FROM python:3.14.10-slim
      RUN useradd logger
      WORKDIR /app
      COPY logger.py .
      USER logger
      CMD ["python", "logger.py"]

      $ docker run --rm -v shift-logs:/logs bay-logger
      PermissionError: [Errno 13] Permission denied: '/logs/shift.log'
    lang: text
    options:
      - "Run it with `--user root`"
      - "Add `--cap-add CHOWN` to the `docker run`"
      - "Drop `--read-only`, so the volume can be written"
      - "Make `/logs` in the image and give it to `logger` before `USER`, with `mkdir` and `chown`"
    answer: 3
    explain: >-
      A new, empty volume starts as a copy of the image's folder, owner included. With no `/logs` in
      the image, Docker makes the mount point as root's, and `logger` can't write there. Root would work,
      but that undoes module 03, and `CHOWN` lets a process change owners, not write. The run here isn't
      read-only, and a volume stays writable when it is.
  - type: choice
    q: "To make the tool smaller, its final stage was changed to `FROM alpine:3.24`. Now it won't start. Why?"
    code: |-
      $ docker run --rm bay-scan:alpine C-321
      docker: Error response from daemon: … exec: "/venv/bin/python": stat /venv/bin/python: no such file or directory
    lang: text
    options:
      - "Alpine can't run Python programs"
      - "The venv's `python` is a link to the Python it was made with, `/usr/local/bin/python`, which the Alpine image doesn't have: ship it on the same version's slim image"
      - "`COPY --from` doesn't copy links"
      - "The venv has to be activated first"
    answer: 1
    explain: >-
      A venv doesn't hold a Python of its own, just a link to the one that made it, so the final stage
      needs the same Python at the same path. `alpine:3.24` has no Python at all. Running it by its path
      needs no activating (Unit 2.1 module 10).
  - type: multi
    q: "Which of these are said in the `docker run` command, not written into the image?"
    options:
      - "`-e SCANNER_URL=http://hold-scanner:8766`"
      - "`COPY scan_crate.py .`"
      - "`--cap-drop ALL`"
      - "`WORKDIR /app`"
    answer: [0, 2]
    explain: >-
      Where the scanner is and how tightly to fence the container are the run's to say, so the same
      image runs in many places. `COPY` and `WORKDIR` are Dockerfile instructions: they happen at
      build time and are part of every container from the image.
  - type: choice
    q: "The tool's multi-stage image came out no smaller than a one-stage slim build of it. Why build on the full image at all?"
    options:
      - "When a requirement has to be compiled, the full image has the compilers and the slim one doesn't: the build stage builds it, and the shipped stage never carries them"
      - "The full image's Python is faster"
      - "A venv can only be made in the full image"
      - "Docker refuses `COPY --from` between images of the same size"
    answer: 0
    explain: >-
      These five pins are pure Python, so nothing needs compiling, and the venv brings its own `pip`.
      The stages cost nothing here and pay the day a requirement ships no ready-built copy for your
      machine. Module 01: the full image is for building, not shipping.
cards:
  - id: what-hardening-adds
    section: "Two images, one inspection"
    front: "What does this unit add to an image, and what to its `docker run`?"
    back: "The image: a slim base and only what runs (multi-stage), a user of its own, exec form, and a healthcheck for a service. The run: `--read-only`, `--cap-drop ALL`, `--security-opt no-new-privileges`, and limits such as `--memory` and `--pids-limit`."
  - id: venv-across-stages
    section: "Building on the full image, shipping on slim"
    front: "How do you ship requirements built in a `python:3.14.10` stage on `python:3.14.10-slim`?"
    back: "In the build stage, `python -m venv /opt/venv` and `/opt/venv/bin/pip install`; in the final stage, `COPY --from=build /opt/venv /opt/venv` and run `/opt/venv/bin/python`. Same Python version, same path."
  - id: volume-takes-owner
    section: "A volume the user can write"
    front: "A non-root container must write to a new named volume on `/records`. What goes in the image?"
    back: "`RUN mkdir /records && chown NAME:NAME /records`, before `USER`: a new, empty volume starts with the image folder's owner."
lab:
  from: okafor
  ai_review: true
  rubric:
    - Each user owns only what its program writes (the tool's records folder), and the code stays root's.
    - The tool's final stage takes only the venv and the tool from the build, with no requirements file or build leftovers.
    - The hold image takes only scanner.py, and nothing else from the folder.
    - Nothing the run passes from outside, such as the scanner's address, is written into either image.
    - "Each instruction earns its place: no steps the images don't need, and nothing repeated."
  task: |-
    Harden the tool's image, give the hold scanner a hardened image of its own, run both locked down
    on `bay-net`, and scan run 33 again.
    On Windows, use Git Bash with `export MSYS_NO_PATHCONV=1` (Unit 2.2, module 01).

    1. Run the setup below. It makes `~/meridian/harden-scanner` with two folders: `tool`, with Unit
       2.2 module 10's `scan_crate.py` and `requirements.txt`, and `hold`, with its `scanner.py`, which
       now also answers `/healthz`. Stay in `~/meridian/harden-scanner`.
    2. Write `tool/Dockerfile` for the scan tool, in two stages. The first starts from
       `python:3.14.10`, makes a venv at `/venv` and installs `requirements.txt` into it. The second
       starts from `python:3.14.10-slim`, takes the venv and `scan_crate.py`, runs as a user of its own
       who owns a `/records` folder and nothing else, and runs the tool from an exec-form `ENTRYPOINT`.
       Build it with `docker build -t bay-scan:2.0 tool`. Paste `cat tool/Dockerfile` in the first box.
    3. Make the hold scanner stop cleanly on SIGTERM: add a handler to `hold/scanner.py` (module 05),
       or plan to run it with `--init`. Write `hold/Dockerfile`: `python:3.14.10-slim`, a user of its
       own, `scanner.py` copied in (it isn't mounted any more), a `HEALTHCHECK` that requests
       `http://127.0.0.1:8766/healthz` every 5 seconds with a 5-second start period, and an exec-form
       `CMD`.
       Build it with `docker build -t hold-scanner:2.0 hold`. Paste `cat hold/Dockerfile` in the
       second box.
    4. Run `docker network create bay-net` (if it says the network already exists, carry on). Start
       the scanner on it, locked down, in one command:

       `docker run -d --name hold-scanner --network bay-net --read-only --cap-drop ALL --security-opt no-new-privileges hold-scanner:2.0`

       If you chose `--init` in step 3, add it before the image name. Wait 10 seconds, then run
       `docker inspect --format '{{.State.Health.Status}}' hold-scanner`. Paste your `docker run`
       command and what `docker inspect` printed in the third box.
    5. Scan run 33 with the tool, locked down the same way, keeping the records on the new volume
       `hardened-records`:

       `for crate in C-321 C-322 C-323 C-324; do docker run --rm --network bay-net --read-only --cap-drop ALL --security-opt no-new-privileges -e SCANNER_URL=http://hold-scanner:8766 -e RECORDS=/records/run33.jsonl -v hardened-records:/records bay-scan:2.0 "$crate"; done`

       Then `docker stop hold-scanner` and
       `docker ps -a --filter name=hold-scanner --format '{{.Names}} {{.Status}}'`. Paste the loop,
       everything it printed, and the listing in the last box. C-323 answers busy, then slowly, then
       properly, counted from when the scanner starts: to scan again from the start,
       `docker restart hold-scanner` first.
    6. When the boxes pass, clean up: `docker rm hold-scanner`, `docker network rm bay-net`,
       `docker volume rm hardened-records`, `docker rmi bay-scan:2.0 hold-scanner:2.0`, then
       `cd ~ && rm -r ~/meridian/harden-scanner`. `docker rmi python:3.14.10` frees the full image's
       space too.
  setup: |-
    mkdir -p ~/meridian/harden-scanner/tool ~/meridian/harden-scanner/hold && cd ~/meridian/harden-scanner
    cat > tool/scan_crate.py <<'PY'
    import argparse
    import json
    import logging
    import os
    import sys
    import time
    
    import requests
    
    TRIES = 3
    
    
    def keep(record):
        path = os.environ.get("RECORDS")
        if path:
            with open(path, "a") as records:
                records.write(record + "\n")
    
    
    def scan(scanner, crate):
        delay = 0.5
        for attempt in range(1, TRIES + 1):
            problem = None
            try:
                response = requests.get(f"{scanner}/crates/{crate}", timeout=2)
                if response.status_code >= 500:
                    problem = response.status_code
            except requests.exceptions.Timeout:
                problem = "Timeout"
            except requests.exceptions.ConnectionError:
                problem = "ConnectionError"
    
            if problem is None:
                if response.status_code >= 400:
                    logging.error(f"{crate}: {response.status_code}, not retrying")
                    return 1
                logging.info(f"{crate}: scanned on try {attempt}")
                record = json.dumps(response.json())
                print(record)
                keep(record)
                return 0
            if attempt == TRIES:
                logging.error(f"{crate}: try {attempt} of {TRIES} failed: {problem}, giving up")
                return 3
            logging.warning(f"{crate}: try {attempt} of {TRIES} failed: {problem}, retrying in {delay} s")
            time.sleep(delay)
            delay = delay * 2
    
    
    def main():
        parser = argparse.ArgumentParser(description="Scan a crate in the hold.")
        parser.add_argument("crate", help="the crate to scan, such as C-321")
        parser.add_argument("--scanner", default=os.environ.get("SCANNER_URL", "http://127.0.0.1:8766"), help="the scanner's address")
        parser.add_argument("--quiet", action="store_true", help="log only warnings and errors")
        args = parser.parse_args()
        if args.quiet:
            level = logging.WARNING
        else:
            level = logging.INFO
        logging.basicConfig(level=level, format="%(levelname)s %(message)s")
        return scan(args.scanner, args.crate)
    
    
    if __name__ == "__main__":
        sys.exit(main())
    PY
    cat > hold/scanner.py <<'PY'
    import json
    import time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    
    CRATES = {
        "C-321": {"crate": "C-321", "run": 33, "received": "2026-09-30", "deck": "B", "mass": 30.0, "consigned_by": "depot stores"},
        "C-322": {"crate": "C-322", "run": 33, "received": "2026-09-30", "deck": "A", "mass": 18.5, "consigned_by": "depot stores"},
        "C-323": {"crate": "C-323", "run": 33, "received": "2026-09-30", "deck": "C", "mass": 61.0, "consigned_by": "depot-sync"},
        "C-324": {"crate": "C-324", "run": 33, "received": "2026-09-30", "deck": "B", "mass": 9.0, "consigned_by": "depot stores"},
    }
    FLAKY = {"C-323": ["busy", "slow", "read"]}
    reads = {}
    
    
    class Scanner(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/healthz":
                self.reply(200, {"ok": True})
                return
            crate = self.path.split("/")[-1]
            if not self.path.startswith("/crates/") or crate not in CRATES:
                self.reply(404, {"error": "no such crate"})
                return
            pattern = FLAKY.get(crate, ["read"])
            step = pattern[reads.get(crate, 0) % len(pattern)]
            reads[crate] = reads.get(crate, 0) + 1
            if step == "busy":
                self.reply(503, {"error": "scanner busy"})
                return
            if step == "slow":
                time.sleep(5)
            self.reply(200, CRATES[crate])
    
        def reply(self, status, data):
            body = json.dumps(data).encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                self.log_message("%s", "nobody was waiting for that reply")
    
    
    print("scanner: answering on port 8766", flush=True)
    try:
        ThreadingHTTPServer(("0.0.0.0", 8766), Scanner).serve_forever()
    except KeyboardInterrupt:
        print("\nscanner: stopped")
    PY
    printf 'certifi==2026.10.23\ncharset-normalizer==3.5.2\nidna==3.20\nrequests==2.34.2\nurllib3==2.8.0\n' > tool/requirements.txt
  boxes:
    - prompt: "What `cat tool/Dockerfile` printed."
      checks:
        - {regex: '(?im)^FROM\s+\S+\s+AS\s+\w', says: "A named build stage", hint: "A stage is named with FROM IMAGE AS NAME (module 02)."}
        - {regex: '(?im)-m\s+venv\s+/venv\b', says: "that makes a venv at /venv"}
        - {regex: '(?im)/venv/bin/(?:pip3?|python3?\s+-m\s+pip)\s+install\b(?:[^\n]|\\\n)*requirements\.txt', says: "and installs the requirements into it", hint: "Is it the venv's own pip, /venv/bin/pip, that installs them?"}
        - {regex: '(?ims)^FROM\s+python:3\.14\.10-slim\b(?:(?!^FROM\s).)*\Z', says: "The final stage starts from python:3.14.10-slim", hint: "Is the slim image's FROM the last FROM in the file?"}
        - {regex: '(?im)^COPY\s+--from=\S+\s+/venv/?\s+/venv/?\s*$', says: "and takes the venv across, to the same path", hint: "A venv works only at the path it was made at."}
        - {regex: '(?im)chown\s[^\n]*\s/records\b', says: "/records is given to the tool's user", hint: "Is /records made and given to the user before USER (module 03)?"}
        - {regex: '(?im)^USER\s+(?!root\s*$|0\s*$)\S+', says: "The tool runs as a user of its own"}
        - {regex: '(?im)^ENTRYPOINT\s*\[\s*"(?:/venv/bin/)?python3?"(?:\s*,\s*"-[^"]*")*\s*,\s*"[^"]*scan_crate\.py"\s*\]\s*$', says: "ENTRYPOINT runs the tool, in exec form", hint: "Exec form is a list in square brackets, each word in double quotes, with the venv's python and then scan_crate.py."}
      example: |
        FROM python:3.14.10 AS build
        RUN python -m venv /venv
        COPY requirements.txt .
        RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

        FROM python:3.14.10-slim
        RUN useradd scan && mkdir /records && chown scan:scan /records
        COPY --from=build /venv /venv
        WORKDIR /app
        COPY scan_crate.py .
        USER scan
        ENTRYPOINT ["/venv/bin/python", "scan_crate.py"]
    - prompt: "What `cat hold/Dockerfile` printed."
      checks:
        - {regex: '(?im)^FROM\s+python:3\.14\.10-slim\b', says: "The scanner starts from python:3.14.10-slim"}
        - {regex: '(?im)^USER\s+(?!root\s*$|0\s*$)\S+', says: "and runs as a user of its own", hint: "Is there a useradd, and a USER after it?"}
        - {regex: '(?im)^\s*HEALTHCHECK\b', says: "A HEALTHCHECK"}
        - {regex: '(?:127\.0\.0\.1|localhost):8766/healthz\b', says: "that asks the scanner's /healthz on port 8766", hint: "The scanner listens on 8766, inside its own container."}
        - {regex: '--interval[ =]5s\b', says: "every 5 seconds", hint: "Is the option before the healthcheck's CMD, with its unit on the number?"}
        - {regex: '--start-period[ =]5s\b', says: "with a 5-second start period", hint: "Is the option before the healthcheck's CMD, with its unit on the number?"}
        - {regex: '(?im)^COPY\s[^\n]*scanner\.py', says: "scanner.py copied into the image", hint: "The scanner isn't mounted any more: the image needs its own copy."}
        - {regex: '(?im)^CMD\s*\[\s*"python3?"(?:\s*,\s*"-[^"]*")*\s*,\s*"[^"]*scanner\.py"\s*\]\s*$', says: "The scanner's CMD, in exec form", hint: "Exec form is a list in square brackets, each word in double quotes, with python and then scanner.py."}
      example: |
        FROM python:3.14.10-slim
        RUN useradd hold
        WORKDIR /srv
        COPY scanner.py .
        USER hold
        HEALTHCHECK --interval=5s --start-period=5s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8766/healthz', timeout=2)"]
        CMD ["python", "scanner.py"]
    - prompt: "Your `docker run` for the scanner, and what `docker inspect` printed."
      checks:
        - {regex: '--network[ =]bay-net\b', says: "On bay-net", hint: "Name already in use? A hold-scanner from Unit 2.2 is still there: docker rm -f hold-scanner, then run it again."}
        - {regex: '--read-only\b', says: "Read-only"}
        - {regex: '(?i)--cap-drop[ =]all\b', says: "Every capability dropped"}
        - {regex: '--security-opt[ =]["'']?no-new-privileges(?:[:=]true)?(?![\w:=-])', says: "No new privileges", hint: "Is it --security-opt no-new-privileges, not set to false?"}
        - {regex: '\bhold-scanner:2\.0\b', says: "The hardened scanner image"}
        - {regex: '^healthy\s*$', says: "and it's healthy", hint: "starting? Does the HEALTHCHECK set --interval=5s and a start period? With the defaults, the first check is 30 seconds in. unhealthy? docker inspect --format '{{json .State.Health}}' hold-scanner shows what the check printed."}
      example: |
        $ docker run -d --name hold-scanner --network bay-net --read-only --cap-drop ALL --security-opt no-new-privileges hold-scanner:2.0
        6373a3dd46e5f3cd37051acec82f8bcef29dfebad66783a9bda7877445d8bd12
        $ docker inspect --format '{{.State.Health.Status}}' hold-scanner
        healthy
    - prompt: "The scan loop, everything it printed, and the listing after `docker stop`."
      checks:
        - {regex: '--read-only\b', says: "The tool runs read-only"}
        - {regex: '(?i)--cap-drop[ =]all\b', says: "with every capability dropped"}
        - {regex: '--security-opt[ =]["'']?no-new-privileges(?:[:=]true)?(?![\w:=-])', says: "and no new privileges"}
        - {regex: '(?:-v|--volume)[ =]hardened-records:/records\b', says: "keeping the records on hardened-records"}
        - {regex: '"crate": "C-321"[^\n]*"consigned_by": "depot stores"', says: "C-321 scanned", hint: "Does ConnectionError show? Is hold-scanner running on bay-net?"}
        - {regex: '"crate": "C-322"[^\n]*"consigned_by": "depot stores"', says: "C-322 scanned"}
        - {regex: '"crate": "C-323"[^\n]*"consigned_by": "depot-sync"', says: "C-323 scanned, consigned by depot-sync", hint: "C-323 answers by how often it's been asked: docker restart hold-scanner, then scan again."}
        - {regex: '"crate": "C-324"[^\n]*"consigned_by": "depot stores"', says: "C-324 scanned"}
        - {not_contains: "PermissionError", says: "The tool's user could write its records", hint: "Does the image make /records and give it to the user before USER?"}
        - {regex: '^hold-scanner Exited \((?:0|143)\)', says: "The scanner stopped when asked, not killed after 10 seconds", hint: "Exited (137)? The SIGTERM wasn't heard: a handler in scanner.py, or --init (module 05)."}
      example: |
        $ for crate in C-321 C-322 C-323 C-324; do docker run --rm --network bay-net --read-only --cap-drop ALL --security-opt no-new-privileges -e SCANNER_URL=http://hold-scanner:8766 -e RECORDS=/records/run33.jsonl -v hardened-records:/records bay-scan:2.0 "$crate"; done
        INFO C-321: scanned on try 1
        {"crate": "C-321", "run": 33, "received": "2026-09-30", "deck": "B", "mass": 30.0, "consigned_by": "depot stores"}
        INFO C-322: scanned on try 1
        {"crate": "C-322", "run": 33, "received": "2026-09-30", "deck": "A", "mass": 18.5, "consigned_by": "depot stores"}
        WARNING C-323: try 1 of 3 failed: 503, retrying in 0.5 s
        WARNING C-323: try 2 of 3 failed: Timeout, retrying in 1.0 s
        INFO C-323: scanned on try 3
        {"crate": "C-323", "run": 33, "received": "2026-09-30", "deck": "C", "mass": 61.0, "consigned_by": "depot-sync"}
        INFO C-324: scanned on try 1
        {"crate": "C-324", "run": 33, "received": "2026-09-30", "deck": "B", "mass": 9.0, "consigned_by": "depot stores"}
        $ docker stop hold-scanner
        hold-scanner
        $ docker ps -a --filter name=hold-scanner --format '{{.Names}} {{.Status}}'
        hold-scanner Exited (0) Less than a second ago
comms:
  open:
    - {from: meridian, text: "CARGO INSPECTION · FINAL ITEM · bay-scan: AS FIRST BUILT · hold scanner: NO IMAGE OF ITS OWN · SIGN-OFF: PENDING"}
    - {from: okafor, text: "The two images that read run 33. Everything the inspector flagged, on both. Then they sign the bay off."}
  lab_done:
    - {from: meridian, text: "bay-scan:2.0 · BUILT ON python:3.14.10, SHIPPED ON slim · USERS: THEIR OWN · hold-scanner:2.0 · healthy · BOTH READ-ONLY, 0 CAPABILITIES · STOPPED ON REQUEST"}
    - {from: okafor, text: "The inspector's signed it. Small, its own user, says when it's sick, stops when it's asked, and can't touch what it shouldn't."}
  complete:
    - {from: okafor, text: "Build it lean, run it as nobody in particular, and fence it in. That's how this bay ships from now on."}
    - {from: meridian, text: "CARGO & FABRICATION · DOCKERFILE HARDENING · ONLINE"}
  window: {complete: aurora}
---

## Two images, one inspection

Unit 2.2's capstone used two programs: the scan tool, shipped as the image `bay-scan`, which runs
once per crate and exits, and the hold's scanner, which runs for hours and answers it. The scanner
ran from the stock `python:3.14.10-slim`, with `scanner.py` mounted in; here it gets an image of its
own. This unit's five modules each add something, and they split between the two:

| | `bay-scan` (the tool) | `hold-scanner` (the service) |
|---|---|---|
| **Build** | **two stages: the full image builds a venv, slim ships it** (modules 01, 02) | one slim stage: `scanner.py` needs only the standard library |
| **User** | **its own, owning only `/records`** (module 03) | its own, writing nothing |
| **Runs** | `ENTRYPOINT` in exec form, once per crate | `CMD` in exec form, **with a healthcheck and a SIGTERM handler** (module 05) |
| **At run time** | **`--read-only`, `--cap-drop ALL`, `no-new-privileges`, a volume for records** (module 04) | **the same, no volume** |

Module 04's limits, `--memory` and `--pids-limit`, go on the run too, once you know what a program
uses; the lab leaves them out to keep the commands short.

**`docker inspect --format '{{.HostConfig.ReadonlyRootfs}} {{.HostConfig.CapDrop}}' NAME`** shows how
a running container was fenced in: `true [ALL]`. `{{.Config.User}}` and `{{.HostConfig.SecurityOpt}}`
add the user and `[no-new-privileges]`.

A healthcheck and a SIGTERM handler are for something that keeps running: the tool is done before
either would matter.

## Building on the full image, shipping on slim

**A venv (Unit 2.1 module 10) can be made in one stage and copied to another.** For the relay, in a
build stage `FROM python:3.14.10`, **`RUN python -m venv /opt/venv` makes it and `RUN
/opt/venv/bin/pip install --no-cache-dir -r requirements.txt` fills it**, with the venv's own `pip`,
by its path. **`COPY requirements.txt .` goes in the build stage, before the install, and only
there**: the final stage, `FROM python:3.14.10-slim`, takes only the venv, with **`COPY --from=build /opt/venv
/opt/venv`**, and **runs `/opt/venv/bin/python` by its path**: no activating, as in Unit 2.1.

**A venv's `python` is a link to the Python that made it, `/usr/local/bin/python`, and the programs in
its `bin`, such as `pip`, start with a shebang (Unit 1.2) naming the venv's own: `#!/opt/venv/bin/python`.**
So **the final stage needs the same Python at the same path, and the venv the same folder**:
the same version's slim image, never Alpine, which has no Python there.

Measure, as module 01 did: with these five pins the two-stage image is about as big as one slim stage
(227 MB against 224 MB on the machine this was written on). All five come ready-built for your
machine, so nothing is compiled, and the venv brings its own `pip`. **The build stage pays the day a requirement has to be compiled**: the full image has the
compilers, and the image you ship never carries them.

**`docker build -t NAME FOLDER` uses `FOLDER` as the build context**, as `.` is the folder you're in:
`docker build -t bay-scan:2.0 tool` builds `tool/Dockerfile`, and its `COPY` takes files from `tool`.

## A volume the user can write

**A named volume that's empty when it's first mounted starts as a copy of the image's folder at that
path, owner included.** So for a relay that runs as `relay` and queues to a volume on `/spool`, **`RUN
mkdir /spool && chown relay:relay /spool`, before `USER`, gives the relay's user the volume, and
nothing else.** Without it, Docker makes the mount point as root's, and the relay fails with
`PermissionError: [Errno 13] Permission denied`, naming the file. A volume that already has files keeps
their owners, so start from a new one; a bind mount copies nothing (Unit 2.2 module 06). **A volume
stays writable under `--read-only`** (module 04), so it's the only thing the container can write.

## The scanner as a service

**It isn't mounted any more: the image `COPY`s `scanner.py` in.** The setup's `scanner.py` answers
**`/healthz`** with `200` when it's up, so its healthcheck asks the scanner itself, at `127.0.0.1:8766`
inside its own container. **With no options, the first check comes 30 seconds in** (module 05's
defaults), **so give it a short `--interval` and a `--start-period`.** It still only catches Ctrl-C
(`KeyboardInterrupt`), so **as process 1 it needs a SIGTERM handler, or `--init`, to stop when asked**:
`Exited (0)` or `(143)`, not `(137)` after 10 seconds.

**On the real station:** this course's `Dockerfile` fetches Pyodide in a stage of its own and copies
only its files across. Its requirements all come ready-built, so the slim stage installs them itself.
It makes `appuser`, leaves the code root's, and runs uvicorn in exec form. `docker-compose.yml` runs
`web` read-only, with every capability dropped, `no-new-privileges`, limits and a healthcheck: all of
this unit, in one service.

## Try it

On Windows, run it in Git Bash with `export MSYS_NO_PATHCONV=1` first (Unit 2.2, module 01), or
`/data` is handed a Windows path.

```bash
docker run -d --name try-locked --read-only --cap-drop ALL --security-opt no-new-privileges --user 1000 alpine:3.24 sleep 600
docker inspect --format 'user={{.Config.User}} read-only={{.HostConfig.ReadonlyRootfs}} dropped={{.HostConfig.CapDrop}} security={{.HostConfig.SecurityOpt}}' try-locked
docker rm -f try-locked
printf 'FROM alpine:3.24\nRUN adduser -D crew && mkdir /data && chown crew:crew /data\n' | docker build -q -t try-owned -
docker run --rm -v try-data:/data try-owned ls -ld /data
docker run --rm -v try-data:/data alpine:3.24 ls -ld /data
docker volume rm try-data
docker rmi try-owned
```

The first `inspect` prints `user=1000 read-only=true dropped=[ALL] security=[no-new-privileges]`. The
new volume `try-data` starts as a copy of the image's `/data`, so `ls -ld` shows `crew crew`. Mounted
in a plain `alpine:3.24` container it's still uid 1000's: `1000 1000`, since that image has no user
named `crew`. The owner went with the volume.
