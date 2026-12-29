---
# A lab (#528), like every Docker module, and the unit's clue (docs/story.md). Every output quoted
# here is from a real run on Docker Engine 29.10.0 with Docker Compose v5.8.0, nginx:1.30-alpine and
# alpine:3.24 (2026-12-29). The setup unpacks the bay's two files from an archive, so the page
# doesn't say what the second one adds or who signed it, and builds the fabricator from Unit 2.2's file (tests/test_compose_unit.py holds
# both). It must be built here: `up` would otherwise look for meridian/fabricator on Docker Hub.
title: More than one file
minutes: 20
story: |
  **Mission log, day 76.** Okafor wants the fabricator's connections checked before the bay goes back to
  full shifts. He has `compose.yaml` open, and it's short and clean: the fabricator is on the bay's closed
  network, with no way out. "That's what the file says," he says. "I've stopped trusting what files say.
  Show me what would run."
quiz:
  - type: choice
    q: "In this folder you run `docker compose up -d`. Where can you reach `web`?"
    code: |-
      $ cat compose.yaml
      services:
        web:
          image: nginx:1.30-alpine
          ports:
            - "127.0.0.1:8000:80"
      $ cat compose.override.yaml
      services:
        web:
          ports:
            - "127.0.0.1:9000:80"
    lang: text
    options:
      - "On 8000 only: the second file needs `-f` to be read"
      - "On 9000 only: the second file replaces the list"
      - "On 8000 and on 9000: Compose loads both files, and adds to the list of ports"
      - "Nowhere: two files that set `ports:` are an error"
    answer: 2
    explain: >-
      `compose.override.yaml` is loaded with no flag, and `ports:` is a list that's added to. To replace it,
      the second file would say `ports: !override`.
  - type: fill
    q: "Which command prints the project as Compose would really run it, with every file merged?"
    answer: ["docker compose config", "compose config"]
    explain: >-
      `docker compose config`. It starts nothing. It also fills in every `${…}`, so its output can hold
      passwords.
  - type: choice
    q: "A server's folder has `compose.yaml` and `compose.override.yaml`. Which command starts the project from the first file alone?"
    options:
      - "`docker compose -f compose.yaml up -d`"
      - "`docker compose up -d compose.yaml`"
      - "`docker compose up -d --no-override`"
      - "`docker compose config up -d`"
    answer: 0
    explain: >-
      With `-f`, Compose reads the files you name and no others. `-f` goes before `up`. After `up`, a
      name is a service's.
  - type: choice
    q: "`compose.yaml` sets `environment:` to `MODE: \"live\"` and `LIMIT: \"40\"`. A second file sets `MODE: \"test\"`. What does the container get?"
    options:
      - "`MODE=test`, and no `LIMIT`"
      - "`MODE=live` and `LIMIT=40`: the first file wins"
      - "Both values of `MODE`, and `LIMIT=40`"
      - "`MODE=test` and `LIMIT=40`"
    answer: 3
    explain: >-
      `environment:` is merged name by name. Where both files set a name, the later file wins. A name only
      one of them sets is kept.
  - type: choice
    q: "A service `loader` has `profiles: [tools]`. You run `docker compose up -d`. What happens to `loader`?"
    options:
      - "It starts last, after the services with no profile"
      - "Nothing: it's left out until you ask for its profile, or name it"
      - "Its container is made, but not started"
      - "Compose stops, and asks which profile you want"
    answer: 1
    explain: >-
      Services with a profile are for when you need them. `docker compose --profile tools up -d` includes
      it, and `docker compose run --rm loader` runs it once.
cards:
  - id: override-loads-itself
    section: "The file nobody mentioned"
    front: "Which second file does `docker compose` load without being asked?"
    accept: ["compose.override.yaml", "docker-compose.override.yml"]
    back: "`compose.override.yaml` (or the older `docker-compose.override.yml`), if it's beside `compose.yaml`."
  - id: compose-config
    section: "What will really run"
    front: "How do you see what Compose would really run, before running it?"
    accept: ["docker compose config"]
    back: "`docker compose config`: every file merged, every `${…}` filled in. Keep its output private if there are passwords."
  - id: merge-rules
    section: "How files merge"
    front: "Two Compose files both set `image:`, `ports:` and `environment:` for one service. What happens to each?"
    back: "`image:` is replaced by the later file's. `ports:` is added to. `environment:` is merged name by name, and the later file wins a clash."
  - id: profiles
    section: "Services you ask for"
    front: "What does `profiles: [tools]` do to a service?"
    back: "`docker compose up` leaves it out, unless you add `--profile tools` or name the service."
lab:
  from: okafor
  task: |-
    Find out what the bay would really run, then add to it without touching its file. On Windows, use Git
    Bash (Unit 2.2, module 01).

    1. Run the setup below. It builds the bay's fabricator, printing a `sha256:` line, and unpacks the
       bay's project into `~/meridian/bay-floor`. Stay in that folder, and read `compose.yaml`. **Don't
       bring anything up yet.**
    2. Print the project as `compose.yaml` **alone** describes it. Paste all of it in the first box.
    3. Print the project as Compose would really run it in this folder. Paste all of it in the second
       box. Compare the two: one service has more than `compose.yaml` gives it. Find the file that adds
       it, and read it.
    4. That file is evidence, so don't delete it. Rename it to `evidence.yaml`, which Compose doesn't load.
       Then repeat step 3's command to see that what it added is gone.
    5. Tonight's shift needs a few changes. Leave `compose.yaml` as it is, and write a second file that
       Compose loads by itself:
       - `dash` is **also** published on port 8089, on this machine only
       - `dash` gets `SHIFT` set to `night`
       - a new service, `probe`, on the network `front`, uses the image `alpine:3.24` to run
         `wget -qO- http://dash/`. It's in the profile `tools`, so a plain `up` leaves it out

       Print the merged project with the profile `tools` on, and paste all of it in the third box.
    6. Bring the project up in the background, without the profile. If port 8089 is taken, pick
       another in your file. If it's 8088, change that one number in `compose.yaml`, and nothing else
       there. The fabricator prints a line and stops, as it's meant to, so list stopped services too:
       `docker compose ps -a --format "{{.Service}} {{.Networks}} {{.Ports}}"`. Then run `probe` once by name,
       in a container that's removed afterwards. Paste what `ps` and `probe` print in the last box.
    7. When the boxes pass, clean up: `docker compose down`, then
       `mv evidence.yaml ~/meridian/ && cd ~ && rm -r ~/meridian/bay-floor`. That keeps the evidence, one
       folder up. Leave the fabricator's image where it is too.
  setup: |-
    mkdir -p ~/meridian/bay-floor && cd ~/meridian/bay-floor
    echo 'RlJPTSBhbHBpbmU6My4yNApMQUJFTCBvcmcub3BlbmNvbnRhaW5lcnMuaW1hZ2UudGl0bGU9ImZhYnJpY2F0b3IiIG9yZy5vcGVuY29udGFpbmVycy5pbWFnZS5jcmVhdGVkPSIyMDI2LTA5LTI4VDA3OjEyOjAwWiIgb3JnLm9wZW5jb250YWluZXJzLmltYWdlLmF1dGhvcnM9ImZhYnJpY2F0aW9uIGJheSIKUlVOIGFkZHVzZXIgLUQgZmFiClVTRVIgZmFiCkNNRCBbImVjaG8iLCAiZmFicmljYXRvcjogcmVhZHkiXQo=' | base64 --decode | docker build -q -t meridian/fabricator:2026-09-28 -
    echo 'H4sIAAAAAAACA+3UTU+DMBwGcM58ioY7s5RXuenB6FkvHjvoZjNoSemmfHsL23RbshgP20GfHwml/TdtA3modNvpXswG3jbehVAnS5KpdU5bmmS5F6UszZI0jsfxiMZJ7hHqXcG6t9y4o3j/Uy/MRlaiL31Cat6/jS0hsuVLURK1lOqjjGYxDXnTSSWmYqeN7bfzCAlJELF8Rt0VlQUtCncLpppQG2m0aoWy+8n3d68lCeJg131+fHp4cQM1H7ZDSth3bVYHiy/cCva712htXG/B50ZW3GpzdNxWGFlLrm4O6oyyLKS3ISvO7TCt6R8Wpk2nh7G220JZYRRvSmLNWvh/5vtXu/zrjTDu7V3kR/BT/hmjU/7zKE/yKf8sSlPk/9r5P41Vw+ei+YoKr2tRh/NhDKzotA37QVXBUVErV9wnLqbnQr3uGqlWx5nbjpW+BwAAAAAAAAAAAAAAAAAAAAC/8gnQdKSSACgAAA==' | base64 --decode | tar -xzf -
  boxes:
    - prompt: "The project, from `compose.yaml` alone."
      checks:
        - {regex: '^  fabricator:\n(?:    .*\n)*?    networks:\n      floor: null\s*$', says: "The fabricator is on the bay's network, floor", hint: "Did you paste all of it, and is compose.yaml unchanged?"}
        - {not_contains: "uplink", says: "And on nothing else", hint: "This is every file merged. Which flag names the one file to read?"}
        - {regex: '^    name: bay-floor_floor\n    internal: true', says: "floor has no way out"}
      example: |
        name: bay-floor
        services:
          dash:
            environment:
              BAY: "3"
              SHIFT: day
            image: nginx:1.30-alpine
            networks:
              floor: null
              front: null
            ports:
              - mode: ingress
                host_ip: 127.0.0.1
                target: 80
                published: "8088"
                protocol: tcp
          fabricator:
            image: meridian/fabricator:2026-09-28
            networks:
              floor: null
        networks:
          floor:
            name: bay-floor_floor
            internal: true
          front:
            name: bay-floor_front
    - prompt: "The project, as Compose would really run it."
      checks:
        - {regex: '^  fabricator:\n(?:    .*\n)*?    networks:\n      floor: null\n      uplink: null', says: "The fabricator is on a second network", hint: "Run it with no -f, before renaming anything. Is it the whole output?"}
        - {contains: "added-by: depot-sync", says: "Whoever added it signed it"}
        - {regex: 'added-on: "?2026-09-30', says: "And dated it"}
      example: |
        name: bay-floor
        services:
          dash:
            environment:
              BAY: "3"
              SHIFT: day
            image: nginx:1.30-alpine
            networks:
              floor: null
              front: null
            ports:
              - mode: ingress
                host_ip: 127.0.0.1
                target: 80
                published: "8088"
                protocol: tcp
          fabricator:
            image: meridian/fabricator:2026-09-28
            labels:
              added-by: depot-sync
              added-on: "2026-09-30"
            networks:
              floor: null
              uplink: null
        networks:
          floor:
            name: bay-floor_floor
            internal: true
          front:
            name: bay-floor_front
          uplink:
            name: bay-floor_uplink
    - prompt: "The project with your own second file, and the profile `tools` on."
      checks:
        - {not_contains: "uplink", says: "The fabricator is back on one network", hint: "Was the file you found renamed, so that Compose doesn't load it?"}
        - {regex: '^  dash:\n(?:    .*\n)*?    ports:\n(?:      .*\n)*?        published: .*\n(?:      .*\n)*?        published: ', says: "dash is published twice", hint: "Does your file list only the new port, under dash?"}
        - {regex: '^        host_ip: 127\.0\.0\.1\n        target: 80\n(?:.*\n)*?        host_ip: 127\.0\.0\.1\n        target: 80\s*$', says: "Both on this machine only, to dash's port 80", hint: "A port with no host_ip line is open on every address. What comes first in a ports: line?"}
        - {regex: '^    environment:\n      BAY: "3"\n      SHIFT: night\s*$', says: "SHIFT is night, and BAY is kept", hint: "Your file needs only the setting that changes."}
        - {regex: '^  probe:\n(?:    .*\n)*?    profiles:\n      - tools\s*$', says: "probe is in the profile tools", hint: "If probe isn't there at all, was the profile on? The flag goes before config."}
        - {regex: '^  probe:\n(?:    .*\n)*?    command:\n(?:      - .*\n)*?      - .*http://dash/?["'']?\s*$', says: "probe's command fetches dash's page"}
        - {regex: '^  probe:\n(?:    .*\n)*?    image: alpine:3\.24\s*\n(?:    .*\n)*?    networks:\n      front: null\s*$', says: "probe uses alpine:3.24, on front"}
      example: |
        name: bay-floor
        services:
          dash:
            environment:
              BAY: "3"
              SHIFT: night
            image: nginx:1.30-alpine
            networks:
              floor: null
              front: null
            ports:
              - mode: ingress
                host_ip: 127.0.0.1
                target: 80
                published: "8088"
                protocol: tcp
              - mode: ingress
                host_ip: 127.0.0.1
                target: 80
                published: "8089"
                protocol: tcp
          fabricator:
            image: meridian/fabricator:2026-09-28
            networks:
              floor: null
          probe:
            profiles:
              - tools
            command:
              - wget
              - -qO-
              - http://dash/
            image: alpine:3.24
            networks:
              front: null
        networks:
          floor:
            name: bay-floor_floor
            internal: true
          front:
            name: bay-floor_front
    - prompt: "What `ps -a` and `probe` printed."
      checks:
        - {regex: '^dash \S+ 127\.0\.0\.1:\d+->80/tcp, 127\.0\.0\.1:\d+->80/tcp', says: "dash answers on both ports", hint: "Was the project brought up after you wrote your file? Is each port published on 127.0.0.1?"}
        - {regex: '^fabricator bay-floor_floor\s*$', says: "The fabricator ran on floor, and nothing else", hint: "Is this ps -a, with step 6's --format, after the file you found was renamed?"}
        - {regex: '\A(?![\s\S]*^probe )', says: "up left probe out", hint: "Was the project brought up without the profile, and does probe have one?"}
        - {contains: "<title>Welcome to nginx!</title>", says: "probe fetched the dashboard's page when asked", hint: "Module 04's command for a one-off container needs only the service's name here."}
      example: |
        dash bay-floor_floor,bay-floor_front 127.0.0.1:8088->80/tcp, 127.0.0.1:8089->80/tcp
        fabricator bay-floor_floor
         Container bay-floor-probe-run-810a5403ca68 Creating
         Container bay-floor-probe-run-810a5403ca68 Created
        <!DOCTYPE html>
        <html>
        <head>
        <title>Welcome to nginx!</title>
        <style>
        html { color-scheme: light dark; }
        body { width: 35em; margin: 0 auto;
        font-family: Tahoma, Verdana, Arial, sans-serif; }
        </style>
        </head>
        <body>
        <h1>Welcome to nginx!</h1>
        <p>If you see this page, nginx is successfully installed and working.
        Further configuration is required for the web server, reverse proxy,
        API gateway, load balancer, content cache, or other features.</p>

        <p>For online documentation and support please refer to
        <a href="https://nginx.org/">nginx.org</a>.<br/>
        To engage with the community please visit
        <a href="https://community.nginx.org/">community.nginx.org</a>.<br/>
        For enterprise grade support, professional services, additional
        security features and capabilities please refer to
        <a href="https://f5.com/nginx">f5.com/nginx</a>.</p>

        <p><em>Thank you for using nginx.</em></p>
        </body>
        </html>
comms:
  open:
    - {from: meridian, text: "bay-floor · compose.yaml: 2 SERVICES, 2 NETWORKS · fabricator: ON floor, CLOSED · FILE UNCHANGED SINCE 2026-09-28"}
    - {from: okafor, text: "That file says the fabricator can't reach anything outside the bay. I'd like to see it, not read it."}
    - {from: okafor, text: "Print what would run. All of it. And don't start anything until you have."}
  lab_done:
    - {from: meridian, text: "bay-floor · fabricator ON uplink: ADDED BY A SECOND FILE · SIGNED: depot-sync · DATED: 2026-09-30 · NOW ON: floor ONLY"}
    - {from: okafor, text: "The same day, and the same name. The image, the user, and now a way out that nobody in this bay asked for."}
    - {from: okafor, text: "It sat next to the file I was reading. I looked at the clean one and called it checked."}
    - {from: mission, text: "Received, and added to the inquiry's file. Keep the original. We don't know what it was for, so don't guess in the log."}
  complete:
    - {from: okafor, text: "What a file says and what runs are two questions. Ask the second one."}
---

## The file nobody mentioned

**If there's a `compose.override.yaml` beside `compose.yaml`, Compose loads both, with no flag and no
message.** (The older name, `docker-compose.override.yml`, works too.) **Compose reads the override second,
whatever order `ls` shows them in.** Despite its name, it doesn't always replace: some settings are
replaced, and others, `ports:` among them, are added to, as *How files merge* says below. **The second file holds only what's different:**

```yaml
services:
  web:
    ports:
      - "127.0.0.1:9100:80"
```

It's meant for what's true on one machine only: a port open on your laptop, or a debugging tool, that the
server shouldn't have. **But anyone who can add a file to that folder can change what the project runs, and
`compose.yaml` won't look any different.**

## What will really run

**`docker compose config` prints the project as Compose would run it: every file merged into one, and every
`${…}` filled in. It starts nothing.** Reading one file tells you what that file says. This tells you what
you'd get.

The output is longer than the files, since Compose writes everything out. Services are in alphabetical order. **A service's networks and ports look like this:**

```yaml
    networks:
      deck: null
      store: null
    ports:
      - mode: ingress
        host_ip: 127.0.0.1
        target: 80
        published: "9100"
        protocol: tcp
```

**`null` is YAML for "nothing here": the service is on `deck` and on `store`, with no extra settings.** The port is `127.0.0.1:9100:80` written out: **`published` is the port on your machine, `target`
the one in the container, and `host_ip` the address.** With no `host_ip` line, it's open on every address.
Ignore `mode`.

| Command | What it prints |
|---|---|
| **`docker compose config`** | **everything, merged** |
| `docker compose config --services` | only the services' names |
| **`docker compose -f compose.yaml config`** | **what that one file says by itself** (`-f` is next) |
| `docker compose ls` | the running projects, and the files each was started from |

**It fills in passwords too, from `.env`. Don't paste its output anywhere public.**

## Naming the files yourself

**`-f FILE`, straight after `docker compose`, names the file to read. Then Compose reads only the files you
name, and no override by itself.** Name several, and they're merged in order:

```bash
docker compose -f compose.yaml -f compose.test.yaml up -d
```

`compose.test.yaml` is a name you choose: Compose reads it only when you name it.

**Use the same `-f` flags for every command on that project**, `down` included. Another command without
them reads a different set of files, and may recreate or miss services.

## How files merge

**The later file wins, and what winning means depends on the setting:**

| Setting | What the later file does |
|---|---|
| a single value, such as `image:`; `command:` too | **replaces it** |
| `ports:` | **adds to the list** |
| `environment:`, `labels:` | **merged name by name; the later file wins where both set one** |
| `networks:` under a service | **adds to them** |
| `volumes:` under a service | adds to them, or replaces the one at the same path in the container |

**So a second file can't take a port away by leaving it out.** To replace a list instead of adding to it,
write `!override` after the colon:

```yaml
services:
  web:
    ports: !override
      - "127.0.0.1:9100:80"
```

**`labels:` are notes on a service, `name: "value"`, like an image's `LABEL`** (Unit 2.2, module 02). They
change nothing about how it runs.

**A second file can add whole services and networks as well.** As ever, a network that a service lists has to
be named in the top-level `networks:` of one of the files.

## Services you ask for

Some services aren't part of normal running: a test, or a tool for looking into the database.
**A profile is a name for a group of optional services. `profiles:` under a service lists the ones it's in, and
`up` leaves it out unless you ask:**

```yaml
services:
  loader:
    image: bay-loader
    profiles:
      - tools
```

A short list can go on one line, in square brackets: `profiles: [tools]` means the same.

- **`docker compose --profile tools up -d` starts the usual services and those in `tools`.** The flag goes
  before the command, and works with `config` too: **without it, `config` leaves `loader` out.**
- **`docker compose run --rm loader` runs it once.** Naming a service is asking for it, so it needs no flag.
- **`docker compose down` leaves a running `loader` behind**, and then can't remove the network it's
  using. `docker compose --profile tools down` takes both.

**A service with no profile can't depend on one that has a profile**: Compose refuses, saying it `depends on
undefined service`, unless that profile is on.

**On the real station:** this course is developed with a `docker-compose.override.yml`. It builds `web` from the
source instead of pulling it, and publishes the database's port on the developer's own machine. The droplet doesn't have the
file, so there the database stays unpublished.

## Try it

```bash
mkdir try-files && cd try-files
cat > compose.yaml <<'END'
services:
  web:
    image: nginx:1.30-alpine
    ports:
      - "127.0.0.1:8092:80"
    environment:
      MODE: "live"
      LIMIT: "40"
END
cat > compose.override.yaml <<'END'
services:
  web:
    ports:
      - "127.0.0.1:8093:80"
    environment:
      MODE: "test"
  loader:
    image: alpine:3.24
    init: true
    command: ["sleep", "600"]
    profiles:
      - tools
END
docker compose -f compose.yaml config
docker compose config
docker compose config --services
docker compose -f compose.yaml -f compose.override.yaml --profile tools config --services
docker compose --profile tools up -d
docker compose ps --format "{{.Service}} {{.Ports}}"
docker compose exec web printenv MODE LIMIT
docker compose ls
docker compose down
docker compose --profile tools down
sed 's/    ports:/    ports: !override/' compose.override.yaml > new.yaml && mv new.yaml compose.override.yaml
cat compose.override.yaml
docker compose config
docker compose run --rm loader echo "asked for by name"
docker compose down
cd .. && rm -r try-files
```

The first `config` has port 8092 and `MODE: live`. The second has both ports, `MODE: test`, and `LIMIT` as it
was, and both show the project's `default` network, which no file mentions. `--services` lists `web`, and also `loader` once the profile is on. `ps` shows both ports on `web`, and `ls` lists both
files. The first `down` removes `web` and stops at the network, `Resource is still in use`: `loader` is still
running, and the second `down` takes it. With `!override`, only 8093 is left.
