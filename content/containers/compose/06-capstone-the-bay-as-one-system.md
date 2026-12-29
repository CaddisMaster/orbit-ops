---
# A lab (#529), the unit's capstone, with ai_review, like Units 2.2 and 2.3's. Every output quoted here
# is from a real run on Docker Engine 29.10.0 with Docker Compose v5.8.0 (2026-12-29). The hold scanner
# is a new program that reads run 33 from Postgres: Unit 2.3's kept its crates in the script. The setup
# gives everything but compose.yaml and .env, so nothing depends on an earlier module's leftovers. The
# second box is `config --no-interpolate`: Compose writes every file the same way there, so the checks
# don't depend on how the learner wrote theirs, and the password isn't in it. Postgres's entrypoint
# can't start with every capability dropped, so records gets no-new-privileges only, like this repo's
# own db. The manifest thread's clue stays module 05's (docs/story.md).
title: "Capstone: the bay as one system"
minutes: 20
story: |
  **Mission log, day 77.** The hold scanner is about to get what it always needed: a database, so that a
  restart doesn't wipe what it knows. "That's three things that need each other," says Okafor. "One file,
  one command, the right order, and nothing open that doesn't have to be. When that's done, the bay runs
  itself, and I can stop worrying about who's on shift."
quiz:
  - type: choice
    q: "`records` won't start. What's the fix?"
    code: |-
      $ cat compose.yaml
      services:
        records:
          image: postgres:16.15-alpine
          environment:
            POSTGRES_USER: "bay"
            POSTGRES_PASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
          cap_drop:
            - ALL
      $ docker compose logs records
      records-1  | chmod: /var/lib/postgresql/data: Operation not permitted
      records-1  | chmod: /var/run/postgresql: Operation not permitted
      records-1  | error: failed switching to 'postgres': operation not permitted
    lang: text
    options:
      - "Add `privileged: true`, which databases need"
      - "Take `cap_drop:` off `records`, and give it `no-new-privileges` instead"
      - "Put a different password in `.env`"
      - "Add `read_only: true`, so that it doesn't try to `chmod`"
    answer: 1
    explain: >-
      This image starts as root, gives the data folder to `postgres`, then switches to that user. Both
      steps need capabilities. `no-new-privileges` doesn't get in the way of them. `privileged: true` goes
      the other way: it takes down most of what fences a container in.
  - type: multi
    q: "Which of these keep the database's port from being published on your machine?"
    options:
      - "It has no `ports:`"
      - "It has `restart: unless-stopped`"
      - "It's only on a network with `internal: true`"
      - "Its password is in `.env`"
    answer: [0, 2]
    explain: >-
      With no `ports:`, nothing on your machine's addresses leads to it. On a network with `internal: true`
      alone, even a `ports:` line would publish nothing. A password decides who gets in once
      they've reached it.
  - type: choice
    q: "You want to show a colleague the whole project, and `.env` holds a real password. Which command's output is safe to send?"
    options:
      - "`docker compose config`"
      - "`docker inspect bay-system-records-1`"
      - "`docker compose exec records env`"
      - "`docker compose config --no-interpolate`"
    answer: 3
    explain: >-
      `--no-interpolate` leaves `${BAY_DB_PASSWORD:?…}` as it's written. The other three all print the
      password itself.
  - type: choice
    q: "In a script, `docker compose up -d` is followed at once by `curl http://127.0.0.1:8766/crates`, which sometimes can't connect. Which change fixes it?"
    options:
      - "`docker compose up -d --wait`, with a healthcheck on `scanner`"
      - "`docker compose up`, without `-d`"
      - "`restart: always` on `scanner`"
      - "Publish the port on every address"
    answer: 0
    explain: >-
      `up -d` returns when `scanner` has started. With `--wait`, it returns when `scanner` is healthy, so
      the script goes on only when there's something to answer.
cards:
  - id: hardening-as-keys
    section: "Hardening, written in the file"
    front: "Which Compose keys are `--read-only`, `--cap-drop ALL` and `--security-opt no-new-privileges`?"
    back: "`read_only: true`, `cap_drop:` with `- ALL`, and `security_opt:` with `- no-new-privileges`."
  - id: postgres-keeps-capabilities
    section: "Hardening, written in the file"
    front: "Why doesn't the `postgres` service get `cap_drop: [ALL]`?"
    back: "Its image starts as root, sets the data folder's owner and switches user, which needs capabilities. It gets `no-new-privileges`."
  - id: config-no-interpolate
    section: "Checking the whole file"
    front: "How do you print the whole project without its secrets?"
    accept: ["docker compose config --no-interpolate"]
    back: "`docker compose config --no-interpolate`: every `${…}` stays as it's written."
lab:
  from: okafor
  ai_review: true
  rubric:
    - Each service has only what it needs, with no port, network, volume or setting that nothing uses.
    - "The service that is less locked down than the others has a comment that gives the true reason: the postgres image starts as root and switches user, and writes outside its volume. Memory and process limits were not asked for."
    - Someone new to the bay could read the file and say what each service is for and what it waits for.
    - The message for a missing password tells the reader what to do about it.
    - The keys are written in the same order and style from one service to the next.
  task: |-
    Write one file that runs the hold scanner, its database, and the job that sets the database up. On
    Windows, use Git Bash with `export MSYS_NO_PATHCONV=1` (Unit 2.2, module 01).

    1. Run the setup below. It makes `~/meridian/bay-system` with `scanner`, the hold scanner and its
       `Dockerfile`, and `bay/tables.sql`, run 33's crates. Stay in that folder. The image makes a user,
       `hold`, and runs as it. The program answers on port 8766, with the crates at `/crates` and `ok` at
       `/healthz`, and stops when it's asked to.
    2. Write `.env`, with a `BAY_DB_PASSWORD` of letters, digits and dashes. Then write `compose.yaml`,
       with three services:

       | | `records` | `tables` | `scanner` |
       |---|---|---|---|
       | **Runs** | `postgres:16.15-alpine` | the same image, as the user `postgres`, with the command `psql -v ON_ERROR_STOP=1 -f /bay/tables.sql` | the image built from `./scanner` |
       | **Settings** | `POSTGRES_USER`, `bay`, and `POSTGRES_PASSWORD` | `PGHOST`, `records`; `PGUSER`, `bay`; and `PGPASSWORD` | the same three |
       | **Storage** | the named volume `records-data` | the folder `./bay`, mounted read-only at `/bay` | none |
       | **Networks** | `store` | `store` | `store` and `front` |
       | **Starts** | first | when `records` is healthy | when `tables` has finished well |

       - Both passwords come from `BAY_DB_PASSWORD`, and Compose refuses to run without it, with a message of
         yours.
       - `store` has no way out. Only `scanner` is published, on port 8766 of this machine only. If 8766
         is taken, change the first number.
       - `records` has a healthcheck every 2 seconds, with 15 retries, that only the real server passes.
         `scanner` has one every 5 seconds that asks its `/healthz`.
       - `records` and `scanner` come back after a crash or a reboot, unless someone had stopped them.
       - The containers of `tables` and `scanner` have a read-only filesystem, and every capability dropped.
         Neither program writes any files. All three services have `no-new-privileges`. Leave out memory
         and process limits.
       - A comment, a line that starts with `#`, says why `records` is less locked down than the others.
    3. Paste `cat compose.yaml` in the first box, and `docker compose config --no-interpolate` in the
       second. Fix what those two boxes say before you go on. The other two show ✗ until you
       fill them in.
    4. Build with `docker compose build`, then bring the project up with `docker compose up -d --wait`. If
       it fails, look at `docker compose ps -a` and the logs, and take the project down with its volume
       before you try again. Then run these, with your own port if you changed it, and paste what they print in the third box:
       1. `docker compose ps -a --format "{{.Service}} {{.Status}}"`
       2. `curl -s http://127.0.0.1:8766/crates`
    5. Log one more crate, in a one-off container of `tables`, with the command
       `psql -c "INSERT INTO crates VALUES ('T-100', 'B', 10.0, 'fabrication bay')"`. It prints
       `INSERT 0 1`, or `duplicate key` if an earlier try already logged it: carry on. Take the project
       down, keeping its volume, and bring it up again as in step 4. Then run these, and paste what they
       print in the last box:
       1. `curl -s http://127.0.0.1:8766/crates`
       2. `docker inspect --format '{{.Name}} user={{.Config.User}} read-only={{.HostConfig.ReadonlyRootfs}} dropped={{.HostConfig.CapDrop}} security={{.HostConfig.SecurityOpt}} restart={{.HostConfig.RestartPolicy.Name}}' bay-system-records-1 bay-system-tables-1 bay-system-scanner-1`

       `records` shows no user, `read-only=false` and nothing dropped. That's right: the lesson says why.
    6. When the boxes pass, clean up: `docker compose down -v`, `docker rmi bay-system-scanner`, then
       `cd ~ && rm -r ~/meridian/bay-system`. The `tables` containers left anonymous volumes, as in
       module 04, and `docker volume prune` clears those: read what it asks before you say yes.
  setup: |-
    mkdir -p ~/meridian/bay-system/scanner ~/meridian/bay-system/bay && cd ~/meridian/bay-system
    cat > scanner/scanner.py <<'PY'
    import signal
    import sys
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    import psycopg


    def query(sql):
        with psycopg.connect(connect_timeout=2) as db:
            return db.execute(sql).fetchall()


    class Scanner(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                if self.path == "/healthz":
                    query("SELECT 1")
                    self.reply(200, "ok\n")
                elif self.path == "/crates":
                    rows = query("SELECT id, deck, mass, consigned_by FROM crates ORDER BY id")
                    self.reply(200, "".join(f"{i} deck {d} {m} kg, {c}\n" for i, d, m, c in rows))
                else:
                    self.reply(404, "no such page\n")
            except psycopg.Error:
                self.reply(503, "the records can't be reached\n")

        def reply(self, status, text):
            body = text.encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)


    def shut_down(signum, frame):
        print("scanner: stopping", flush=True)
        sys.exit(0)


    signal.signal(signal.SIGTERM, shut_down)
    try:
        count = query("SELECT count(*) FROM crates")[0][0]
    except psycopg.Error as problem:
        print(f"scanner: no records, giving up: {problem}", flush=True)
        sys.exit(1)
    print(f"scanner: ready, {count} crates on file", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8766), Scanner).serve_forever()
    PY
    printf 'psycopg==3.3.11\npsycopg-binary==3.3.11\n' > scanner/requirements.txt
    printf 'FROM python:3.14.10-slim\nRUN useradd hold\nWORKDIR /srv\nCOPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\nCOPY scanner.py .\nUSER hold\nCMD ["python", "scanner.py"]\n' > scanner/Dockerfile
    cat > bay/tables.sql <<'END'
    CREATE TABLE IF NOT EXISTS crates (id text PRIMARY KEY, deck text, mass numeric, consigned_by text);
    INSERT INTO crates VALUES
      ('C-321', 'B', 30.0, 'depot stores'),
      ('C-322', 'A', 18.5, 'depot stores'),
      ('C-323', 'C', 61.0, 'depot-sync'),
      ('C-324', 'B', 9.0, 'depot stores')
    ON CONFLICT DO NOTHING;
    END
    chmod -R a+rX bay scanner
  boxes:
    - prompt: "What `cat compose.yaml` printed."
      checks:
        - {regex: '\$\{BAY_DB_PASSWORD:\?[^}]+\}', says: "BAY_DB_PASSWORD is required, with a message", hint: "Which form of ${…} stops Compose when the variable isn't set (module 03)?"}
        - {regex: '\A(?![\s\S]*^[^#\n]*(?:POSTGRES_|PG)PASSWORD["'']?\s*[:=]\s*["'']?[^\s"''$])', says: "No password is written in the file", hint: "Do both POSTGRES_PASSWORD and PGPASSWORD get theirs from BAY_DB_PASSWORD?"}
        - {contains: "no-new-privileges", says: "The hardening is in the file"}
        - {regex: '(?:^|\s)#\s*\S', says: "A comment says why records is less locked down", hint: "A comment is a line that starts with #. The lesson says what the postgres image does as it starts."}
      example: |
        services:
          records:
            # Less locked down than the others: this image starts as root, switches to the user
            # postgres, and writes outside its volume, so it can't drop its capabilities or be read-only.
            image: postgres:16.15-alpine
            environment:
              POSTGRES_USER: "bay"
              POSTGRES_PASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
            volumes:
              - records-data:/var/lib/postgresql/data
            networks:
              - store
            healthcheck:
              test: ["CMD", "pg_isready", "-h", "127.0.0.1", "-U", "bay"]
              interval: 2s
              retries: 15
            restart: unless-stopped
            security_opt:
              - no-new-privileges

          tables:
            image: postgres:16.15-alpine
            command: ["psql", "-v", "ON_ERROR_STOP=1", "-f", "/bay/tables.sql"]
            user: postgres
            environment:
              PGHOST: "records"
              PGUSER: "bay"
              PGPASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
            volumes:
              - ./bay:/bay:ro
            networks:
              - store
            depends_on:
              records:
                condition: service_healthy
            read_only: true
            cap_drop:
              - ALL
            security_opt:
              - no-new-privileges

          scanner:
            build: ./scanner
            environment:
              PGHOST: "records"
              PGUSER: "bay"
              PGPASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
            ports:
              - "127.0.0.1:8766:8766"
            networks:
              - front
              - store
            depends_on:
              tables:
                condition: service_completed_successfully
            healthcheck:
              test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8766/healthz', timeout=2)"]
              interval: 5s
            restart: unless-stopped
            read_only: true
            cap_drop:
              - ALL
            security_opt:
              - no-new-privileges

        networks:
          front:
          store:
            internal: true

        volumes:
          records-data:
    - prompt: "What `docker compose config --no-interpolate` printed."
      checks:
        - {regex: '^  records:\n(?:    .*\n)*?    healthcheck:\n      interval: 2s\n      retries: 15\n(?:      .*\n)*?      test:\n(?:        - .*\n)*?        - (?:-h\n        - \S|.*-h[ =]?\S|.*--host)', says: "records is checked every 2 seconds, 15 times, over the network", hint: "Does the test ask the way another container would (module 04)? Are interval: and retries: as the task says?"}
        - {regex: '^  records:\n(?!(?:    .*\n)*?    ports:)', says: "records publishes nothing"}
        - {regex: '^        source: records-data\n        target: /var/lib/postgresql/data\s*$|^      - source: records-data\n        target: /var/lib/postgresql/data\s*$', says: "The database's files are on records-data", hint: "Is the volume mounted at the folder where this image keeps its data (module 03)?"}
        - {regex: '^  records:\n(?:    .*\n)*?    networks:\n      store: null\n(?!      )[\s\S]*^  scanner:\n(?:    .*\n)*?    networks:\n      front: null\n      store: null\n(?!      )[\s\S]*^  tables:\n(?:    .*\n)*?    networks:\n      store: null\n(?!      )', says: "Each service is on the networks in the table, and no others", hint: "Only scanner is on two. A service with no networks: list is on default."}
        - {regex: '^  tables:\n(?:    .*\n)*?      (?:- |  )read_only: true\n(?:        .*\n)*?        target: /bay\s*$', says: "tables can read ./bay and not change it", hint: "This is about the mounted folder, not the container's own filesystem."}
        - {regex: '^  store:\n(?:    .*\n)*?    internal: true\s*$', says: "store has no way out", hint: "Which line, under store in the top-level networks:, closes it (module 02)?"}
        - {regex: '^  tables:\n(?:    .*\n)*?    depends_on:\n      records:\n        condition: service_healthy\s*$', says: "tables waits until records is healthy"}
        - {regex: '^  scanner:\n(?:    .*\n)*?    depends_on:\n(?:      .*\n)*?      tables:\n        condition: service_completed_successfully\s*$', says: "scanner waits until tables has finished well"}
        - {regex: '^  scanner:\n(?:    .*\n)*?    healthcheck:\n      interval: 5s\n(?:      .*\n)*?.*:8766/healthz', says: "scanner's healthcheck asks its /healthz, every 5 seconds", hint: "The image has Python and no wget. The lesson has a test of that kind."}
        - {regex: '^  scanner:\n(?:    .*\n)*?    ports:\n      - host_ip: 127\.0\.0\.1\n(?:        .*\n)*?        target: 8766\s*\n(?!      - )', says: "scanner is published on this machine only", hint: "A port with no host_ip line is open on every address."}
      example: |
        name: bay-system
        networks:
          front:
            name: bay-system_front
          store:
            internal: true
            name: bay-system_store
        services:
          records:
            environment:
              POSTGRES_PASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
              POSTGRES_USER: bay
            healthcheck:
              interval: 2s
              retries: 15
              test:
                - CMD
                - pg_isready
                - -h
                - 127.0.0.1
                - -U
                - bay
            image: postgres:16.15-alpine
            networks:
              store: null
            restart: unless-stopped
            security_opt:
              - no-new-privileges
            volumes:
              - source: records-data
                target: /var/lib/postgresql/data
                type: volume
                volume: {}
          scanner:
            build:
              context: /home/cadet/meridian/bay-system/scanner
              dockerfile: Dockerfile
            cap_drop:
              - ALL
            depends_on:
              tables:
                condition: service_completed_successfully
                required: true
            environment:
              PGHOST: records
              PGPASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
              PGUSER: bay
            healthcheck:
              interval: 5s
              test:
                - CMD
                - python
                - -c
                - import urllib.request; urllib.request.urlopen('http://127.0.0.1:8766/healthz',
                  timeout=2)
            networks:
              front: null
              store: null
            ports:
              - host_ip: 127.0.0.1
                mode: ingress
                protocol: tcp
                published: "8766"
                target: 8766
            read_only: true
            restart: unless-stopped
            security_opt:
              - no-new-privileges
          tables:
            cap_drop:
              - ALL
            command:
              - psql
              - -v
              - ON_ERROR_STOP=1
              - -f
              - /bay/tables.sql
            depends_on:
              records:
                condition: service_healthy
                required: true
            environment:
              PGHOST: records
              PGPASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
              PGUSER: bay
            image: postgres:16.15-alpine
            networks:
              store: null
            read_only: true
            security_opt:
              - no-new-privileges
            user: postgres
            volumes:
              - bind:
                  create_host_path: true
                read_only: true
                source: /home/cadet/meridian/bay-system/bay
                target: /bay
                type: bind
        volumes:
          records-data:
            name: bay-system_records-data
    - prompt: "`ps -a`, and the crates from the scanner."
      checks:
        - {regex: '^records Up .*\(healthy\)', says: "records is healthy"}
        - {regex: '^tables Exited \(0\)', says: "tables finished with exit status 0", hint: "docker compose logs tables says what psql didn't like."}
        - {regex: '^scanner Up .*\(healthy\)', says: "scanner is healthy", hint: "docker inspect --format '{{json .State.Health}}' bay-system-scanner-1 shows what its checks printed."}
        - {regex: '^C-321 .*\n(?:.*\n)*?C-322 .*\n(?:.*\n)*?C-323 .*\n(?:.*\n)*?C-324 ', says: "The scanner has all four of run 33's crates", hint: "If curl printed nothing, did up have --wait, and is the port the one you published?"}
      example: |
        records Up 8 seconds (healthy)
        scanner Up 5 seconds (healthy)
        tables Exited (0) 6 seconds ago
        C-321 deck B 30.0 kg, depot stores
        C-322 deck A 18.5 kg, depot stores
        C-323 deck C 61.0 kg, depot-sync
        C-324 deck B 9.0 kg, depot stores
    - prompt: "The crates after `down` and `up`, and how the three containers are locked down."
      checks:
        - {regex: '^T-100 deck B 10(?:\.0)? kg, fabrication bay\s*$', says: "The crate you logged outlived its container", hint: "Did the INSERT print INSERT 0 1, and was the volume kept when the project was taken down?"}
        - {regex: '^C-324 ', says: "with run 33's crates"}
        - {regex: '(?i)^/bay-system-scanner-1 user=hold(?::\S+)? read-only=true dropped=\[ALL\] security=\[no-new-privileges(?:[:=]true)?\]', says: "scanner: its own user, read-only, no capabilities, no new privileges", hint: "Which key is missing? The lesson's table has all of them."}
        - {regex: '(?i)^/bay-system-tables-1 user=(?:postgres|70)(?::\S+)? read-only=true dropped=\[ALL\] security=\[no-new-privileges(?:[:=]true)?\]', says: "tables: the same, as postgres", hint: "Which key sets the user a container runs as?"}
        - {regex: '^/bay-system-records-1 .*security=\[no-new-privileges(?:[:=]true)?\]', says: "records: no new privileges"}
        - {regex: '^/bay-system-records-1 .*restart=unless-stopped\s*$', says: "records comes back by itself"}
        - {regex: '^/bay-system-scanner-1 .*restart=unless-stopped\s*$', says: "and so does scanner"}
        - {regex: '^/bay-system-tables-1 .*restart=(?:no|on-failure)?\s*$', says: "tables runs once, and isn't started again when it finishes", hint: "A job with always or unless-stopped would run over and over."}
      example: |
        C-321 deck B 30.0 kg, depot stores
        C-322 deck A 18.5 kg, depot stores
        C-323 deck C 61.0 kg, depot-sync
        C-324 deck B 9.0 kg, depot stores
        T-100 deck B 10.0 kg, fabrication bay
        /bay-system-records-1 user= read-only=false dropped=[] security=[no-new-privileges] restart=unless-stopped
        /bay-system-tables-1 user=postgres read-only=true dropped=[ALL] security=[no-new-privileges] restart=no
        /bay-system-scanner-1 user=hold read-only=true dropped=[ALL] security=[no-new-privileges] restart=unless-stopped
comms:
  open:
    - {from: meridian, text: "BAY SYSTEM · SERVICES NEEDED: 3 · FILES THAT DESCRIBE THEM: 0"}
    - {from: okafor, text: "Database, tables, scanner. You've done every piece of this already, one at a time. Now do it once, in one file."}
    - {from: okafor, text: "I'm going to read it like an inspector. If something's open, I'll ask you why."}
  lab_done:
    - {from: meridian, text: "bay-system · records: HEALTHY, NOT PUBLISHED · tables: DONE · scanner: HEALTHY · ONE COMMAND · CRATES KEPT ACROSS RESTART"}
    - {from: okafor, text: "I looked for a door you'd left open, and there isn't one. Print that file. It goes where the sheet of commands used to be."}
  complete:
    - {from: okafor, text: "One file says what the bay is. Anybody on any shift can bring it up, and it comes up right."}
    - {from: meridian, text: "CARGO & FABRICATION · DOCKER COMPOSE · ONLINE"}
    - {from: mission, text: "Good work down there. Three supply ships dock next week, each with computers of its own. We'll need to talk about running more than one machine."}
  window: {complete: shuttle-dock}
---

## Three services, one system

**Work out what each service needs before you write a line.** Four questions cover it, and each module
answered one:

| Ask of each service | Keys | Module |
|---|---|---|
| Who has to reach it, and whom does it reach? | `networks:`, `ports:`, `internal: true` | 02 |
| What does it have to know, and what must it keep? | `environment:`, `${NAME:?…}`, `volumes:` | 03 |
| What has to be ready before it? | `healthcheck:`, `depends_on:` | 04 |
| What happens when it stops? | `restart:` | 04 |

**A service with no `ports:` isn't published on your machine at all, and on a network with `internal: true`
alone it can't be.** Most services should have neither a port nor a way out.

**Write one service, check it with `docker compose config`, then write the next.** A mistake is much easier
to find in ten lines than in sixty.

**`psql` and many other Postgres programs read `PGHOST`, `PGUSER` and `PGPASSWORD`: which server to connect to,
as whom, and with what password.** So the same three settings serve the job, which runs `psql`, and the scanner, which uses `psycopg`, Python's
library for Postgres. A one-off `psql -c "…"` in `tables` needs no more options. The host is the database's
service name.

## Hardening, written in the file

**Unit 2.3's `docker run` options are keys under a service:**

| `docker run` | In `compose.yaml` |
|---|---|
| `--user crew` | **`user: crew`**, if the image doesn't set one |
| `--read-only` | **`read_only: true`** |
| `--tmpfs /tmp` | `tmpfs:`, with `- /tmp` |
| `--cap-drop ALL` | **`cap_drop:`, with `- ALL`** |
| `--security-opt no-new-privileges` | **`security_opt:`, with `- no-new-privileges`** |
| `--memory 128m`, `--pids-limit 50` | `mem_limit: 128m`, `pids_limit: 50` |

For a relay that writes only to `/tmp`:

```yaml
services:
  relay:
    build: ./relay
    read_only: true
    tmpfs:
      - /tmp
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges
```

In the file, they can't be forgotten on the night somebody else starts the bay. **Leave `tmpfs:` out for a
program that writes nothing.** Limits come once you know what a program uses.

**`read_only: true` closes the container's own filesystem. A mounted folder is separate: end its `volumes:`
line with `:ro`, as with `-v`** (Unit 2.2, module 06): `- ./charts:/charts:ro`.

**Lock down each service as far as its program allows, and know why when it's less.** **The `postgres` image
starts as root, gives its data folder to the user `postgres`, and switches to that user. That takes
capabilities, so with `cap_drop: ALL` it stops with `Operation not permitted`.** It also writes
outside its volume, so `read_only: true` would stop it too. `no-new-privileges` doesn't get in its way, so it
gets that one. Say so in a comment: **in YAML, a line that starts with `#` is for people, and Compose skips it.** The job uses the same image but
runs only `psql`, a program that needs none of it, so it can have everything: **`user: postgres` starts it as that user from the
beginning.**

## Checking the whole file

**`docker compose config --no-interpolate` prints the whole project with every `${…}` left as it's written, so
the password isn't in it.** Compose puts the keys in an order of its own, but nothing is lost. Read it as
Okafor will: which services have `ports:`, which networks have no `internal: true`, and who waits for whom.

**`docker compose build` builds the image of every service that has `build:`, and starts nothing.** Run it again
after you change a file that goes into the image.

**`docker compose up -d --wait` then returns when everything is healthy**, and `curl` has something to talk to.
Plain `up -d` returns as soon as the last container has started, which for a server is a moment too soon. A finished `tables` doesn't make `--wait` fail here, because `scanner` depends on it
(module 04).

**A scanner's healthcheck needs a program its image has.** A `python` slim image has no `wget` or `curl`, so
Python makes the request (Unit 2.3, module 05). In `test:`, the code after `-c` is one item of the list:

```yaml
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9000/status', timeout=2)"]
      interval: 10s
```

**On the real station:** you've now written the shape of the file this course runs from. Its
`docker-compose.yml` has `db`, with a healthcheck, a named volume, `no-new-privileges` and no `ports:`, and
`web`, which waits for `db` to be healthy, is published on `127.0.0.1` only, and is read-only with every capability dropped. A release
changes the tables first, with a one-off `docker compose run --rm`, and only then starts the new `web`.

## Try it

On Windows, run it in Git Bash with `export MSYS_NO_PATHCONV=1` first (Unit 2.2, module 01), or `/tmp/note` is
handed a Windows path.

```bash
mkdir try-system && cd try-system
cat > compose.yaml <<'END'
services:
  relay:
    image: alpine:3.24
    init: true
    command: ["sleep", "600"]
    user: nobody
    environment:
      RELAY_KEY: ${RELAY_KEY:?set it in .env}
    read_only: true
    tmpfs:
      - /tmp
    cap_drop:
      - ALL
    security_opt:
      - no-new-privileges
    healthcheck:
      test: ["CMD", "touch", "/tmp/ok"]
      interval: 1s
END
echo 'RELAY_KEY=k-90-amber' > .env
docker compose config | grep RELAY_KEY
docker compose config --no-interpolate | grep RELAY_KEY
docker compose up -d --wait
docker compose exec relay id
docker compose exec relay touch /tmp/note
docker compose exec relay touch /note
docker compose exec relay grep -E 'CapBnd|NoNewPrivs' /proc/self/status
docker compose down
cd .. && rm -r try-system
```

The first `config` shows the key, `k-90-amber`. With `--no-interpolate` it's still `${RELAY_KEY:?set it in .env}`.
`id` prints `uid=65534(nobody)`. `touch /tmp/note` prints nothing, since `/tmp` is writable, and `touch /note`
gets `Read-only file system`. The last command shows `NoNewPrivs` as `1`, and
`CapBnd` as all zeros. That line is the most the container's programs could ever get, and it's what
`cap_drop:` empties: without it, it would be Docker's usual `00000000a80425fb`.
