---
# A lab (#526), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 with Docker Compose v5.8.0 and postgres:16.15-alpine (2026-12-28). The lab gives the
# SQL to type, since no module teaches it. psql connects over the container's own socket, which the
# image trusts, so no step asks for the password. "Ready, not just started" is module 04's: here the
# learner waits and tries again. The examples are `|2` because two start with spaces, which
# YAML would otherwise take for the block's indentation.
title: Settings and data
minutes: 20
story: |
  **Mission log, day 74.** The bay's records are moving off paper and into a database. The night shift
  has it running already, with the password written in `compose.yaml`, in the bay's repository, for
  anyone who clones it. "And it's been taken down and brought back twice," says Okafor. "Ask it what's in
  the hold." It doesn't know.
quiz:
  - type: choice
    q: "`gauge` stops with `GAUGE_LIMIT is not set`. Why?"
    code: |-
      $ cat .env
      GAUGE_LIMIT=40
      $ cat compose.yaml
      services:
        gauge:
          image: bay-gauge
    lang: text
    options:
      - "`.env` needs quotes: `GAUGE_LIMIT=\"40\"`"
      - "`.env` only fills in `${…}` in `compose.yaml`. Nothing there passes `GAUGE_LIMIT` to the container"
      - "The file must be called `gauge.env`, after the service"
      - "`.env` is read only by `docker compose up --build`"
    answer: 1
    explain: >-
      Compose reads `.env` to fill in the file, and stops there. To hand the variable to the container,
      give `gauge` an `environment:` line, `GAUGE_LIMIT: ${GAUGE_LIMIT}`, or `env_file: .env`, which
      passes every line of it.
  - type: choice
    q: "A Postgres service has run for a month on a named volume. You change its password in `.env` and run `docker compose up -d`. The container is recreated, and programs using the new password get `password authentication failed`. Why?"
    options:
      - "`up -d` doesn't read `.env` again: it needs `--build`"
      - "The password has to be in `compose.yaml` itself"
      - "Postgres takes a day to apply a new password"
      - "The image uses `POSTGRES_PASSWORD` only when it first sets up an empty data folder, and the volume already has data"
    answer: 3
    explain: >-
      The container has the new value, but the password that counts is stored in the database, on the
      volume, from the first start. `ALTER USER`, a line of SQL, changes it there. Deleting the volume would also work, and
      would delete the records with it.
  - type: choice
    q: "You run `docker compose down` on a project with a database on a named volume. What's left?"
    options:
      - "The volume, with the data in it, and the images"
      - "Nothing: `down` removes everything the project made"
      - "The containers, stopped"
      - "The volume, but empty"
    answer: 0
    explain: >-
      `down` removes containers and networks. Named volumes stay, and the next `up` mounts the same one.
      Only `down -v` deletes them.
  - type: fill
    q: "In `${STORES_KEY__set it in .env}`, which two characters replace `__` so that Compose refuses to run while `STORES_KEY` isn't set?"
    answer: [":?"]
    explain: >-
      `${STORES_KEY:?set it in .env}`. `:-` in the same place gives a default instead, and with neither,
      Compose warns and uses nothing at all.
  - type: choice
    q: "Compose refuses this file with `service \"stores\" refers to undefined volume stores-data`. `stores-data` is meant to be a named volume. What's missing?"
    code: |-
      services:
        stores:
          image: bay-stores
          volumes:
            - stores-data:/data
    lang: yaml
    options:
      - "`docker volume create stores-data`, run first"
      - "`./` in front of `stores-data`"
      - "A top-level `volumes:` that names `stores-data`"
      - "Quotes around `stores-data:/data`"
    answer: 2
    explain: >-
      Like networks, named volumes are declared at the left edge of the file: `volumes:`, and
      `stores-data:` under it. Compose then makes the volume itself. With `./` it would be a bind mount
      of a folder, which needs no declaring, and isn't what was meant.
cards:
  - id: dot-env-fills-the-file
    section: "Values from outside the file"
    front: "Does a variable in the project's `.env` reach the containers?"
    back: "Not by itself. It fills in `${NAME}` in `compose.yaml`; `environment:` or `env_file:` passes a value on to a container."
  - id: required-variable
    section: "Values from outside the file"
    front: "What do `${KEY:-abc}` and `${KEY:?set KEY}` do when `KEY` isn't set?"
    back: "`:-` uses `abc` instead. `:?` stops Compose with your message."
  - id: down-v
    section: "Data that outlives the container"
    front: "What does `docker compose down -v` delete that `docker compose down` keeps?"
    back: "The project's named volumes, and all the data in them. It doesn't ask first."
  - id: postgres-password-once
    section: "A database in the file"
    front: "You change `POSTGRES_PASSWORD` for a database that already has data. What happens to its password?"
    back: "Nothing: the image uses it only to set up an empty data folder. `ALTER USER`, inside Postgres, changes it."
lab:
  from: okafor
  task: |-
    Give the bay's database a password that isn't in the file, and data that outlives its container. On
    Windows, use Git Bash (Unit 2.2, module 01).

    Two commands are used several times (the first is one command over two lines, joined by its `\`):

    ```bash
    docker compose exec records psql -U bay -c "CREATE TABLE crates (id text, note text)" \
      -c "INSERT INTO crates VALUES ('C-323', 'sealed')"
    docker compose exec records psql -U bay -c "SELECT * FROM crates"
    ```

    The first **writes** the record, and has worked when it prints `CREATE TABLE` and `INSERT 0 1`. The
    second **reads** it. After an `up`, Postgres needs a few seconds. Until it's ready, either command
    fails with `psql: error: connection to server …`, whatever comes after that: wait, and run it again.
    `relation "crates" already exists` means the record was written on an earlier try: carry on.

    1. Run the setup below. It makes `~/meridian/bay-records`, a Git repository where the night shift
       committed `compose.yaml`, password and all. Stay in that folder.
    2. See the problem first. Bring the project up, write the record, take the project down, bring it up
       again, and read the record. Paste what reading prints in the first box.
    3. Take the project down. Then edit `compose.yaml`:
       - the password comes from a variable, `BAY_DB_PASSWORD`, and Compose refuses to run, with a
         message of yours, when it isn't set
       - the data is on a named volume, `records-data`, mounted where this image keeps it
    4. Bring the project up without setting the variable. It refuses. Paste what it prints in the second
       box.
    5. The old password is in Git's history for good, so choose a new one, of letters, digits and dashes.
       Put it in `.env`, and make Git ignore that file. Don't commit anything. Bring the project up, write
       the record, take the project down, bring it up again, and read the record. Then run
       `git status --short`. Paste what reading and `git status` print in the third box.
    6. Take the project down **and delete its volume**. Bring it up, and read the record once more. Paste
       what taking it down printed, and what reading printed, in the last box.
    7. When the boxes pass, clean up: `docker compose down -v`, then `cd ~ && rm -rf
       ~/meridian/bay-records`. Step 2 left two anonymous volumes, one for each container.
       `docker volume prune` clears those: it asks first, and removes every anonymous volume on your
       machine that no container uses, so say no if you aren't sure about the others.
  setup: |-
    mkdir -p ~/meridian/bay-records && cd ~/meridian/bay-records && git init -q
    cat > compose.yaml <<'END'
    services:
      records:
        image: postgres:16.15-alpine
        environment:
          POSTGRES_USER: "bay"
          POSTGRES_PASSWORD: "airlock-7"
    END
    git add compose.yaml && git -c user.name=night-shift -c user.email=night-shift@bay.invalid -c commit.gpgsign=false commit -qm "Run the records database"
  boxes:
    - prompt: "What reading the record printed, the way the night shift ran it."
      checks:
        - {contains: 'relation "crates" does not exist', says: "The new container doesn't have the record", hint: "Was the project taken down with down, and brought up again, before reading?"}
      example: |2
        ERROR:  relation "crates" does not exist
        LINE 1: SELECT * FROM crates
                              ^
    - prompt: "What `up` printed with no password set."
      checks:
        - {regex: 'required variable BAY_DB_PASSWORD is missing a value', says: "Compose refuses to run without BAY_DB_PASSWORD", hint: "Which form of ${…} stops Compose when the variable isn't set? Is there a .env already?"}
        - {regex: 'is missing a value: \S', says: "With a message of yours", hint: "What comes after the two characters that make it required?"}
      example: |2
        error while interpolating services.records.environment.POSTGRES_PASSWORD: required variable BAY_DB_PASSWORD is missing a value: put it in .env, never in this file
    - prompt: "The record after `down` and `up`, and `git status --short`."
      checks:
        - {regex: 'C-323\s*\|\s*sealed', says: "The record outlived the container", hint: "Is records-data mounted at the folder where this image keeps its data?"}
        - {regex: '^(?:\?\?|A[ M]) \.gitignore\s*$', says: "Git sees a new .gitignore", hint: "Which file tells Git what to ignore? If you committed it, git status no longer lists it: git reset --soft HEAD~1 undoes that commit."}
        - {regex: '\A(?![\s\S]*^(?:\?\?|A[ M]) \.env\s*$)', says: "Git doesn't see .env", hint: "Which file holds the password, and is it listed for Git to ignore?"}
      example: |2
          id   |  note
        -------+--------
         C-323 | sealed
        (1 row)
         M compose.yaml
        ?? .gitignore
    - prompt: "Taking it down with its volume, and reading the record after."
      checks:
        - {regex: 'Volume bay-records_records-data\s+Removed\b', says: "The named volume was deleted", hint: "Which flag makes down delete volumes too?"}
        - {contains: 'relation "crates" does not exist', says: "The record went with the volume"}
      example: |2
         Container bay-records-records-1 Removed
         Volume bay-records_records-data Removed
         Network bay-records_default Removed
        ERROR:  relation "crates" does not exist
        LINE 1: SELECT * FROM crates
                              ^
comms:
  open:
    - {from: meridian, text: "BAY RECORDS · DATABASE: UP · PASSWORD: IN THE REPOSITORY · CRATES ON FILE: 0"}
    - {from: okafor, text: "Every crate in that hold got logged last night. Twice. Ask the database and it's never heard of them."}
    - {from: okafor, text: "Get the password out of the file, and get the records somewhere that outlives the container."}
  lab_done:
    - {from: meridian, text: "bay-records · PASSWORD: NOT IN FILE · RECORDS: ON records-data · AFTER down: KEPT · AFTER down -v: GONE"}
    - {from: okafor, text: "Good. C-323 stays on the books now. And you've seen what that one flag does, on a day it didn't matter."}
  complete:
    - {from: okafor, text: "Containers are disposable. Records aren't. Know which command you're typing."}
---

## Settings in the file

**`environment:` under a service sets its container's variables, like `-e`.** You used it in module 01.
**For many settings, `env_file: gauge.env` under a service passes it every `NAME=value` line of that
file, like `--env-file`.** If both set the same name, `environment:` wins.

But `compose.yaml` belongs in Git, and **a password in a committed file is a password everyone who
clones it has**, even after a later commit deletes it (Unit 1.3).

## Values from outside the file

**`${NAME}` in `compose.yaml` is replaced by a variable's value before Compose does anything else.**
**The value comes from a file called `.env` beside `compose.yaml`, or from your shell, which wins if
both have it.** (In the shell, it has to be `export`ed, as in Unit 2.2, module 04.)

```yaml
services:
  stores:
    image: bay-stores
    environment:
      STORES_KEY: ${STORES_KEY:?set it in .env}
      STORES_LIMIT: ${STORES_LIMIT:-40}
```

**`.env` holds one `NAME=value` a line, with `=`, not YAML's colon:**

```text
STORES_KEY=k-51-blue
```

Quotes around a value are dropped, here and in an `env_file:`. **A `$` in a value starts another variable:
`KEY=pa$word` becomes `pa`, with only a warning. Use letters, digits and dashes, or single quotes,
`'pa$word'`.** In `compose.yaml` itself, write a real `$` as `$$`.

| In `compose.yaml` | If the variable isn't set, or, for the last two, is empty |
|---|---|
| `${NAME}` | Compose warns, and uses nothing at all: an empty password, say |
| **`${NAME:-VALUE}`** | **uses `VALUE`, a default** |
| **`${NAME:?MESSAGE}`** | **refuses to run: `required variable NAME is missing a value: MESSAGE`** |

**Use `:?` for anything the service can't do without.** The refusal starts `error while interpolating`:
interpolating is filling in the `${…}`. It stops every command that reads the file,
`down` included, until the variable is set.

**`.env` fills in the file. It doesn't reach the containers by itself**: above, `stores` gets
`STORES_KEY` because `environment:` passes it on. `env_file: .env` would pass on every line of it.

**Keep `.env` out of Git: put a line saying `.env` in `.gitignore`** (Unit 1.3), and give people the
names to set some other way, such as a `.env.example` with no real values. Whoever can run Docker on
the machine can still read every setting, with `docker inspect` (Unit 2.2, module 04).

## Data that outlives the container

Module 01 said that what a container wrote goes when `down` removes it. **To keep it, mount a named
volume (Unit 2.2, module 06): `volumes:` under the service, with one `NAME:/path` a line, and the name
again in a top-level `volumes:`.**

```yaml
services:
  stores:
    image: bay-stores
    volumes:
      - stores-data:/data

volumes:
  stores-data:
```

**Leave the top-level one out, and Compose stops with `refers to undefined volume`.** A path that starts
with `./` is a bind mount, a folder of yours, and isn't declared. **On your machine, the volume is the
project's name, an underscore and its name:** in the folder `yard`, `yard_stores-data`.

| Command | Containers | Named volumes |
|---|---|---|
| `docker compose down` | removed | **kept: the next `up` mounts them again** |
| **`docker compose down -v`** | removed | **deleted, with everything in them, without asking** |

## A database in the file

**The `postgres` image runs PostgreSQL, a database server.** `postgres:16.15-alpine` is version 16.15, on
Alpine. One server can hold several databases, and has users of its own, which aren't Linux accounts:

| Setting | What it does |
|---|---|
| `POSTGRES_USER` | the server's user to make, and a database of the same name for it |
| `POSTGRES_PASSWORD` | that user's password; the image won't start without one |
| **`/var/lib/postgresql/data`** | **the folder where this image keeps its data: mount the volume there** |

**With nothing mounted there, the image asks Docker for an anonymous volume (Unit 2.2, module 06).** `down`
leaves it behind, and the next container gets a new, empty one, so the data is as good as gone.

**The image uses the two variables once, when it sets up an empty data folder.** With data already on the
volume, a new `POSTGRES_PASSWORD` changes nothing: the old password still works, and the new one gets
`password authentication failed`. Changing it later takes a line of SQL, `ALTER USER`, which the lab
doesn't need.

**`psql` is Postgres's own command, already in the image: `psql -U USER -c "SQL"` connects as that user
and runs one line of SQL**, the language databases are asked in. **Run inside the database's own
container, it isn't asked for the password; other containers are.** The lab gives you the SQL. It uses a
**table**, a named set of rows: `CREATE TABLE` makes one, `INSERT` adds a row, and `SELECT * FROM crates`
prints every row. **`relation "crates" does not exist` means there's no such table.**

**Postgres takes a few seconds to be ready after its container starts**, longest the first time, while it
sets up the data folder. **Until then, `psql` fails with a line starting `psql: error: connection to
server`.** The rest of the line varies, `No such file or directory` or even `database "bay" does not
exist`: wait, and try again. Module 04 is about that wait.

**On the real station:** this course's `docker-compose.yml` takes the database's password from
`${DB_PASSWORD}`, and the version of `web` to run from `${TAG:?…}`, so a deploy that forgot to say which version stops
at once. Both are in a `.env` that Git ignores. The learner's progress, yours included, is on a named
volume, `postgres_data`. Releases never use `down -v`.

## Try it

```bash
mkdir try-settings && cd try-settings
cat > compose.yaml <<'END'
services:
  stores:
    image: alpine:3.24
    init: true
    command: ["sleep", "600"]
    environment:
      STORES_KEY: ${STORES_KEY:?set it in .env}
      STORES_LIMIT: ${STORES_LIMIT:-40}
    volumes:
      - stores-data:/data

volumes:
  stores-data:
END
docker compose up -d
printf 'STORES_KEY="k-51-blue"\nUNUSED=1\n' > .env
docker compose up -d
docker compose exec stores printenv STORES_KEY STORES_LIMIT UNUSED
awk '{print} /init: true/ {print "    env_file: .env"}' compose.yaml > new.yaml && mv new.yaml compose.yaml
docker compose up -d
docker compose exec stores printenv UNUSED
docker compose exec stores sh -c 'echo "crate 12" >> /data/log.txt'
docker compose down
docker volume ls --filter name=try-settings
docker compose up -d
docker compose exec stores cat /data/log.txt
docker compose down -v
docker volume ls --filter name=try-settings
cd .. && rm -r try-settings
```

The first `up` refuses: `STORES_KEY` isn't set. After `.env` is written, `printenv` prints `k-51-blue`,
without its quotes, and the default, `40`. It prints nothing for `UNUSED`: that line is in `.env`, but
nothing passes it on. The `awk` line adds `env_file: .env` to the service, and then it prints `1`. After `down`, `try-settings_stores-data` is still listed, and the new container
reads `crate 12` from it. After `down -v`, the list is only its heading.
