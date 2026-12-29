---
# A lab (#527), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 with Docker Compose v5.8.0 and postgres:16.15-alpine (2026-12-29). The setup's
# import/ledger.sql only waits 8 seconds: without it, Postgres is up in about a second and the cold
# start is a race that `tables` sometimes wins. It also keeps the image's temporary first-time server
# up long enough that a pg_isready without -h fails every time, which is the trap the lesson teaches.
title: Ready, not just started
minutes: 20
story: |
  **Mission log, day 75.** The bay was started from nothing last night, on a new disk. One command, no
  errors. This morning the database is up, and the hold scanner isn't. "It asked for its records before
  the database could answer," says Okafor, "and then it gave up. Everything in that file started. That
  isn't the same as everything working."
quiz:
  - type: choice
    q: "`web` still fails on a cold start with `Connection refused` from `db`. Why doesn't this file prevent it?"
    code: |-
      services:
        db:
          image: postgres:16.15-alpine
        web:
          image: bay-web
          depends_on:
            - db
    lang: yaml
    options:
      - "`depends_on:` needs `db` to publish a port"
      - "`web` has to come after `db` in the alphabet"
      - "The short form waits only until `db`'s container has started, not until Postgres can answer"
      - "`depends_on:` is only read by `docker compose run`"
    answer: 2
    explain: >-
      The list form means `condition: service_started`, and a started container may still be setting
      itself up. Give `db` a `healthcheck:`, and have `web` wait for `condition: service_healthy`.
  - type: choice
    q: "A job, `tables`, creates the database's tables and exits. `web` needs those tables. Which condition should `web` put on `tables`?"
    options:
      - "`service_completed_successfully`"
      - "`service_healthy`"
      - "`service_started`"
      - "None: a job that has exited can't be depended on"
    answer: 0
    explain: >-
      It waits for the job to exit with status 0. `service_started` would let `web` go while the tables
      are still being made, and a job that ends has no health to wait for.
  - type: choice
    q: "On a brand-new volume, `db` turns `healthy`, and the service waiting for it still gets `Connection refused`. The test is `[\"CMD\", \"pg_isready\", \"-U\", \"stock\"]`. What's wrong?"
    options:
      - "`pg_isready` needs the password"
      - "`interval:` is too short for a new volume"
      - "The test has to run in the waiting service's container"
      - "Without `-h 127.0.0.1` it asks over the socket, and the image's temporary first-time server answers there"
    answer: 3
    explain: >-
      While the image sets up an empty data folder, it runs a temporary server that listens only on the
      socket inside the container. With `-h 127.0.0.1`, the test asks over the network, as other services
      do, and passes only when the real server is up.
  - type: fill
    q: "In `docker compose run ____ tables`, which option removes the container when the command ends?"
    answer: ["--rm"]
    explain: >-
      `--rm`, as with `docker run`. Without it, every `run` leaves a stopped container behind.
  - type: choice
    q: "A service has `restart: unless-stopped`. You stop it with `docker compose stop`, and the machine reboots. What happens?"
    options:
      - "It starts again: every restart policy survives a reboot"
      - "It stays stopped, because you stopped it on purpose"
      - "It starts again, but only if its healthcheck passes"
      - "Its container is removed"
    answer: 1
    explain: >-
      That's the difference from `always`, which would start it again when Docker does. Had it been
      running at the reboot, `unless-stopped` would have brought it back too.
cards:
  - id: service-healthy
    section: "Waiting for the right moment"
    front: "A service should start only when `db` can answer. What do you write, and where?"
    back: "A `healthcheck:` on `db`, and `depends_on:` with `db:` and `condition: service_healthy` on the service that waits."
  - id: completed-successfully
    section: "Waiting for the right moment"
    front: "What does `condition: service_completed_successfully` wait for?"
    back: "For a one-off job to finish with exit status 0. If the job fails, the service that waits is never started."
  - id: pg-isready-host
    section: "A healthcheck in the file"
    front: "Why does a Postgres healthcheck use `pg_isready -h 127.0.0.1`?"
    back: "Without `-h` it asks over the socket, where a temporary server answers during first-time setup. With it, only the real server passes."
  - id: compose-run-rm
    section: "A job you run once"
    front: "What does `docker compose run --rm SERVICE COMMAND` do?"
    back: "Starts what the service depends on, runs `COMMAND` in a new container with that service's settings, and removes it afterwards."
lab:
  from: okafor
  task: |-
    Make the bay come up in the right order, from nothing, every time. On Windows, use Git Bash
    (Unit 2.2, module 01).

    1. Run the setup below. It makes `~/meridian/bay-start`. Stay in that folder, and read
       `compose.yaml`. There are three services: `records`, the database; `tables`, a job that creates
       the `crates` table and exits; and `scanner`, which counts the crates once, then stays up. The
       `PG…` settings tell `psql` where to connect, and as whom; `-f` runs a file of SQL, and
       `-v ON_ERROR_STOP=1` makes `psql` stop and fail at the first error. `import` stands in for the
       bay's old ledger: the image runs it once, on an empty volume, and it takes about 8 seconds.
    2. See the problem first. Run `docker compose up -d`. It reports no error. Wait 5 seconds, run
       `docker compose ps -a --format "{{.Service}} {{.Status}}"`, and paste what it prints in the first
       box. The logs of `scanner` say why.
    3. Take the project down **with its volume**, so that the next start is a cold one too.
    4. Edit `compose.yaml` so that:
       - `records` has a healthcheck that passes only when Postgres can answer the other services. Check
         every 2 seconds, and allow at least 15 failures
       - `tables` waits until `records` is healthy
       - `scanner` waits until `tables` has finished, and finished well
       - `records` and `scanner` come back by themselves after a crash or a power cut, but not if
         someone had stopped them on purpose
    5. Bring it up again. It takes 10 to 20 seconds now, or about 30 if the healthcheck never passes.
       Paste everything `up` prints in the second box. If it ends with an error:
       - `records` is `unhealthy`: see what its checks printed, as the lesson shows
       - `tables` didn't complete: was `records` called healthy too soon?

       **After any change, take the project down with its volume before you bring it up again.**
       Otherwise it isn't a cold start, and old logs can stay.
    6. Run step 2's `ps` command again, then `docker compose logs scanner`, then
       `docker inspect bay-start-records-1 bay-start-scanner-1 --format "{{.Name}} {{.HostConfig.RestartPolicy.Name}}"`.
       Paste what all three print in the third box.
    7. Take the project down, this time **keeping** the volume. Without bringing it up, run
       `psql -c "SELECT * FROM crates"` in a new, one-off container of the `scanner` service that is
       removed afterwards. Then run step 2's `ps` command once more. Paste what both print in the last
       box.
    8. When the boxes pass, clean up: `docker compose down -v`, then
       `cd ~ && rm -rf ~/meridian/bay-start`. `tables` and `scanner` use the `postgres` image, so each of
       their containers left an anonymous volume, as in module 03. `docker volume prune` clears those: it
       asks first, and removes every anonymous volume that no container uses.
  setup: |-
    mkdir -p ~/meridian/bay-start/bay ~/meridian/bay-start/import && cd ~/meridian/bay-start
    echo 'BAY_DB_PASSWORD=k-51-blue' > .env
    echo 'SELECT pg_sleep(8);' > import/ledger.sql
    cat > bay/tables.sql <<'END'
    CREATE TABLE IF NOT EXISTS crates (id text PRIMARY KEY, note text);
    INSERT INTO crates VALUES ('C-323', 'sealed'), ('C-324', 'open') ON CONFLICT DO NOTHING;
    END
    cat > bay/scanner.sh <<'END'
    trap "exit 0" TERM
    count=$(psql -At -c "SELECT count(*) FROM crates") || { echo "scanner: no records, giving up"; exit 1; }
    echo "scanner: ready, $count crates on file"
    while true; do sleep 1; done
    END
    cat > compose.yaml <<'END'
    services:
      records:
        image: postgres:16.15-alpine
        environment:
          POSTGRES_USER: "bay"
          POSTGRES_PASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
        volumes:
          - records-data:/var/lib/postgresql/data
          - ./import:/docker-entrypoint-initdb.d:ro
      tables:
        image: postgres:16.15-alpine
        command: ["psql", "-v", "ON_ERROR_STOP=1", "-f", "/bay/tables.sql"]
        environment:
          PGHOST: "records"
          PGUSER: "bay"
          PGPASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
        volumes:
          - ./bay:/bay:ro
      scanner:
        image: postgres:16.15-alpine
        command: ["sh", "/bay/scanner.sh"]
        environment:
          PGHOST: "records"
          PGUSER: "bay"
          PGPASSWORD: ${BAY_DB_PASSWORD:?set it in .env}
        volumes:
          - ./bay:/bay:ro

    volumes:
      records-data:
    END
  boxes:
    - prompt: "`docker compose ps -a` after a cold start, as the bay had it."
      checks:
        - {regex: '^records Up ', says: "The database is up", hint: "Is this step 2's ps command, with its --format?"}
        - {regex: '^tables Exited \([1-9]\d*\)', says: "The job that makes the table failed", hint: "Was this the first start, before any change to the file? If the project had been up before, take it down with its volume and start again."}
        - {regex: '^scanner Exited \([1-9]\d*\)', says: "The scanner gave up"}
      example: |
        records Up 5 seconds
        scanner Exited (1) 5 seconds ago
        tables Exited (2) 2 seconds ago
    - prompt: "Everything `up` printed, with the order in the file."
      checks:
        - {regex: 'bay-start_records-data"?\s+Created\b', says: "A cold start, on a new volume", hint: "Paste all that up printed. If there's no line about the volume, take the project down with its volume first."}
        - {regex: 'bay-start-records-1\s+Healthy\b', says: "Compose waited for the database to be healthy", hint: "Does records have a healthcheck, and does tables wait for service_healthy?"}
        - {regex: 'bay-start-tables-1\s+Exited\b', says: "Then for the job to finish well", hint: "If tables shows Error, the database was called healthy too soon: does the test ask the way another container would? If it shows Started, nothing waits for it to finish."}
        - {regex: 'bay-start-scanner-1\s+Started\b', says: "And only then started the scanner"}
      example: |2
         Network bay-start_default Creating
         Volume bay-start_records-data Creating
         Volume bay-start_records-data Created
         Network bay-start_default Created
         Container bay-start-records-1 Creating
         Container bay-start-records-1 Created
         Container bay-start-tables-1 Creating
         Container bay-start-tables-1 Created
         Container bay-start-scanner-1 Creating
         Container bay-start-scanner-1 Created
         Container bay-start-records-1 Starting
         Container bay-start-records-1 Started
         Container bay-start-records-1 Waiting
         Container bay-start-records-1 Healthy
         Container bay-start-tables-1 Starting
         Container bay-start-tables-1 Started
         Container bay-start-tables-1 Waiting
         Container bay-start-tables-1 Exited
         Container bay-start-scanner-1 Starting
         Container bay-start-scanner-1 Started
    - prompt: "`ps -a`, the scanner's logs, and the two restart policies."
      checks:
        - {regex: '^records Up .*\(healthy\)', says: "The database is healthy", hint: "Which key gives a service a health status?"}
        - {regex: '^tables Exited \(0\)', says: "The job finished with exit status 0"}
        - {regex: '^scanner Up ', says: "The scanner is still running"}
        - {contains: "scanner: ready, 2 crates on file", says: "The scanner found its records"}
        - {not_contains: "giving up", says: "At the first try, with no crash on the way", hint: "What should scanner wait for? If you've fixed that since, take the project down with its volume and start again: the old container keeps its old logs."}
        - {regex: '^/?bay-start-records-1 unless-stopped\s*$', says: "The database comes back by itself, unless it was stopped on purpose", hint: "Which restart policy fits? always brings back even a service that was stopped on purpose."}
        - {regex: '^/?bay-start-scanner-1 unless-stopped\s*$', says: "And so does the scanner"}
      example: |
        records Up 12 seconds (healthy)
        scanner Up 1 second
        tables Exited (0) 1 second ago
        scanner-1  | scanner: ready, 2 crates on file
        /bay-start-records-1 unless-stopped
        /bay-start-scanner-1 unless-stopped
    - prompt: "The crates, read in a one-off container."
      checks:
        - {regex: 'C-323\s*\|\s*sealed', says: "The crates are there", hint: "Was the volume kept when the project was taken down?"}
        - {regex: '^records Up .*\(healthy\)', says: "The database was started for it, and waited for", hint: "Is step 2's ps command here too, run after the one-off?"}
        - {regex: '^tables Exited \(0\)', says: "And so was the job"}
        - {regex: '\A(?![\s\S]*^scanner )', says: "The scanner service itself isn't running", hint: "Was the project taken down first, and did you use the command that makes a new container, not up or exec?"}
      example: |2
         Network bay-start_default Creating
         Network bay-start_default Created
         Container bay-start-records-1 Creating
         Container bay-start-records-1 Created
         Container bay-start-tables-1 Creating
         Container bay-start-tables-1 Created
         Container bay-start-records-1 Starting
         Container bay-start-records-1 Started
         Container bay-start-records-1 Waiting
         Container bay-start-records-1 Healthy
         Container bay-start-tables-1 Starting
         Container bay-start-tables-1 Started
         Container bay-start-tables-1 Waiting
         Container bay-start-tables-1 Exited
         Container bay-start-scanner-run-730e684f07d7 Creating
         Container bay-start-scanner-run-730e684f07d7 Created
          id   |  note
        -------+--------
         C-323 | sealed
         C-324 | open
        (2 rows)

        records Up 2 seconds (healthy)
        tables Exited (0) Less than a second ago
comms:
  open:
    - {from: meridian, text: "COLD START · records: STARTED · tables: FAILED · scanner: FAILED · ORDER: NONE GIVEN"}
    - {from: okafor, text: "Three things started in the same second, and two of them needed the first one to be finished. Nobody told them to wait."}
    - {from: okafor, text: "Tell them. I want to start that bay from nothing and not think about it."}
  lab_done:
    - {from: meridian, text: "bay-start · records: HEALTHY · tables: DONE, EXIT 0 · scanner: READY, 2 CRATES ON FILE · RETRIES: 0"}
    - {from: okafor, text: "Database, tables, scanner. In that order, and nobody standing over it. Now I can cut the power."}
  complete:
    - {from: okafor, text: "\"It's started\" is the beginning of the answer. Ask what it's ready for."}
---

## Started isn't ready

The hold scanner reads its records from the database as it starts, and stops if it can't. The database had
started, too. **A container has started as soon as its program is running. It's ready when the program can do its
job.** Between the two, a database may be setting up its files, for a second or for minutes. Whatever
connects in between gets `Connection refused`.

**`docker compose up -d` starts every service at about the same time, and calls that success.** It prints
no error if a program stops a second later. **`docker compose ps -a` shows it: `Exited (1)`** (without `-a`,
stopped services aren't listed), **and `docker compose logs SERVICE` says why.**

A **cold start** is a start from nothing: no containers, and here an empty volume too. It's the slowest
start a database has, so test with it: `docker compose down -v`, then `up`.

## A healthcheck in the file

Compose can wait for a service to be ready, if it can tell. **`healthcheck:` under a service is Unit 2.3's
`HEALTHCHECK`, written in the file, and replaces the image's own if it has one:**

```yaml
services:
  relay:
    image: bay-relay
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://127.0.0.1:9000/status"]
      interval: 5s
      retries: 10
```

**`test:` is a list: `"CMD"`, then the command and each of its arguments, in quotes.** Docker runs it
inside the service's own container. **`interval:`, `timeout:`, `retries:` and `start_period:` are the options
you know**, the last with an underscore for its hyphen. A plain count such as `10` needs no quotes here. Set
`interval:`: **the first check comes one interval after the start, and the default is 30 seconds**, which
everything that waits would wait too. (During a `start_period:`, checks come every 5 seconds instead.) Interval times retries is roughly how long the service has before it's
called `unhealthy`. **If that happens, `docker inspect --format '{{json .State.Health}}' hold-relay-1` shows what
each check printed** (the folder here is `hold`).

**Postgres brings its own test, `pg_isready`: it exits 0 when the server accepts connections.** `-U NAME`
says which user to ask as, and it needs no password. **Always give it `-h 127.0.0.1`, two items in the
list.** On an empty data folder, the image first runs a temporary server to set things up, then stops it and
starts the real one. **While it sets up, it runs any `.sql` files mounted in `/docker-entrypoint-initdb.d`**, so
a long one makes the first start slow. **The temporary server can be reached only from inside the container,
through a Unix socket, and that's where `pg_isready` asks if you leave out `-h`.** A Unix socket is a file that
programs on one machine talk through. It has no port, unlike the network sockets `ss` lists (Unit 1.4). So it says ready, and other
services still get `Connection refused`. **`-h 127.0.0.1` asks over the network, where only the real
server answers.**

## Waiting for the right moment

**`depends_on:` under a service names the services it waits for, and `condition:` says until when.** Each name ends in a colon, with no dash, and its
`condition:` is indented under it:

```yaml
services:
  dash:
    image: bay-dash
    depends_on:
      relay:
        condition: service_healthy
      stock-list:
        condition: service_completed_successfully
```

| `condition:` | Waits until the other service |
|---|---|
| `service_started` | has started, ready or not |
| **`service_healthy`** | **passes its healthcheck; it needs one** |
| **`service_completed_successfully`** | **has finished, with exit status 0: for a job, not a server** |

**Waits chain.** If `dash` waits for `stock-list`, and `stock-list` for `relay`, then `dash` needn't list `relay`.

**The short form, a list with `- relay`, means `service_started`.** It sets the order and doesn't wait for
ready, so it wouldn't have helped the scanner.

**`up` shows the waiting: `Healthy` when a check has passed, and `Exited` when a job has finished well.** If
what it waits for fails, `up` stops with an error, and the service that waited is never started:
`service "stock-list" didn't complete successfully: exit 3`, or `dependency failed to start: container
hold-relay-1 is unhealthy`.

**`depends_on:` is Compose's, and works only when you run `docker compose`.** If the machine reboots, Docker
brings containers back by itself, in no set order, and nothing waits. That's what `restart:` is for, below.

## A job you run once

**A service whose program finishes is a job**, such as one that creates a database's tables. In `ps -a` it's
`Exited (0)`, which is what you want. **`up` runs a finished job again every time, so make it safe to
repeat**: `CREATE TABLE IF NOT EXISTS`, not `CREATE TABLE`.

**`docker compose run --rm SERVICE COMMAND` runs one command in a new container with that service's
settings, and removes the container when it ends.** Without `COMMAND`, it runs the service's own. **It starts
what the service depends on first, and waits for it as `up` does**, but not the service itself. The new
container is called something like `hold-dash-run-5c1e…`. `exec`, which you know, needs a container that's already running.

**`docker compose up -d --wait` returns only when every service is running, and healthy if it has a
healthcheck.** It's for scripts, which can then use the project at once. One surprise: **a job that nothing
depends on makes `--wait` fail when it finishes**, even with exit status 0.

## Coming back after a crash

**`restart:` under a service is `docker run`'s `--restart`, with the same four policies** (Unit 2.2, module
03): `"no"`, the default, `on-failure`, `always` and `unless-stopped`. **`unless-stopped` starts the service
again after a crash, and when Docker or the machine restarts, unless you had stopped it.** `always` brings
back even one you had stopped, the next time Docker restarts. `"no"` needs its quotes: YAML can read a bare
`no` as false. No policy acts on `unhealthy`: only a container that stops is restarted.

```yaml
services:
  relay:
    image: bay-relay
    restart: always
```

**After a reboot, this is how a project recovers**: a service that comes up before its database crashes, is
started again, and soon finds it. A service with no policy stays down, and so does everything that needs
it: give one to the database too.

**A restart policy isn't a way to set the order.** On a cold start the scanner would crash and return until
the database answered, and look fixed, with logs full of failures that hide the ones that matter. **Use
`depends_on:` for the start, and `restart:` for what goes wrong later.** Don't give a job `always` or
`unless-stopped`: it would run again each time it finished.

**On the real station:** this course's `web` waits for `db` with `condition: service_healthy`, and `db`'s
test is `pg_isready`. That test leaves out `-h`, so it could be fooled the first time, on an empty volume;
since then the data has always been there. Both are `restart: always`, so they come back when the server reboots. A release changes the
database's tables with `docker compose run --rm`, before the new `web` starts.

## Try it

```bash
mkdir try-ready && cd try-ready
cat > compose.yaml <<'END'
services:
  gauge:
    image: alpine:3.24
    init: true
    command: ["sh", "-c", "sleep 5; touch /tmp/ready; sleep 600"]
    healthcheck:
      test: ["CMD", "test", "-f", "/tmp/ready"]
      interval: 1s
      retries: 20
  setup:
    image: alpine:3.24
    command: ["echo", "setup: done"]
    depends_on:
      gauge:
        condition: service_healthy
  dash:
    image: alpine:3.24
    init: true
    command: ["sleep", "600"]
    restart: unless-stopped
    depends_on:
      setup:
        condition: service_completed_successfully
END
docker compose up -d
docker compose ps -a --format "{{.Service}} {{.Status}}"
docker compose down
docker compose run --rm dash echo "one-off: hello"
docker compose ps -a --format "{{.Service}} {{.Status}}"
docker compose up -d --wait && echo "all ready"
docker compose down
sed 's/"echo", "setup: done"/"false"/' compose.yaml > new.yaml && mv new.yaml compose.yaml
docker compose up -d
docker compose ps -a --format "{{.Service}} {{.Status}}"
docker compose down
cd .. && rm -r try-ready
```

The first `up` takes about 6 seconds: `gauge` turns `Healthy`, `setup` runs and has `Exited`, and `dash` is
`Started`. `ps -a` shows `gauge` as `(healthy)` and `setup` as `Exited (0)`. After `down`, `run` starts
`gauge` and `setup` again before it prints `one-off: hello`, and `ps -a` lists those two, with no `dash`.
`up -d --wait` ends with `all ready`. The `sed` line then makes the job run `false`, a command that only fails.
Now `up` stops with `service "setup" didn't complete successfully: exit 1`, and `ps -a` shows `dash` as
`Created`: it never started.
