---
# A lab (#524), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 with Docker Compose v5.8.0, nginx:1.30-alpine and alpine:3.24 (2026-12-28). In a
# terminal Compose redraws its progress lines, so a paste holds their final state (`Running`,
# `Started`, `Removed`); piped, it prints every step. The lab's checks accept both. This is the first
# YAML a learner writes here, so the lesson teaches the little Compose needs.
title: One file for the bay
minutes: 20
story: |
  **Mission log, day 72.** The bay's containers are started from a page of `docker run` commands taped
  beside the console, and only one person on the shift types them correctly. Last night somebody else
  did it: the dashboard came up on every address, and the label printer didn't come up at all. "One
  file," says Okafor. "It says what the bay runs. Then anybody can start it."
quiz:
  - type: choice
    q: "You fix a bug in `./gauge/gauge.py`, run `docker compose up -d` again, and the bug is still there. Why?"
    code: |-
      $ cat compose.yaml
      services:
        gauge:
          build: ./gauge
      $ docker compose up -d
       ✔ Container deck-gauge-1 Running    0.0s
    lang: text
    options:
      - "Compose reads `compose.yaml` only once: run `docker compose down` before every change"
      - "`up` builds an image only when there isn't one yet, so it kept the old image: run `docker compose up -d --build`"
      - "`build:` needs the script's name, `./gauge/gauge.py`"
      - "`-d` hides the new version: run `up` without it"
    answer: 1
    explain: >-
      `Running` means Compose left the container alone. Nothing in `compose.yaml` changed, and the image
      already existed, so `up` saw nothing to do. `--build` builds again first, and since the image is
      then different, the container is recreated from it. A `down` and `up` wouldn't help: the old image
      is still there.
  - type: choice
    q: "Compose refuses this file with `services.image must be a mapping`. What's wrong?"
    code: |-
      services:
        beacon:
        image: nginx:1.30-alpine
    lang: yaml
    options:
      - "`image:` lines up with `beacon:`, so it's read as a second service: indent it two more spaces"
      - "The image's name needs quotes"
      - "`beacon:` needs a `name:` line under it"
      - "`services:` should be indented too"
    answer: 0
    explain: >-
      Indentation is the structure. `image:` at the same depth as `beacon:` is another service, one
      named `image`, and a service has to be a mapping of settings, not a piece of text. Two more spaces
      put it inside `beacon`.
  - type: choice
    q: "In a folder called `dock`, `compose.yaml` has a service `crane`. What is its container called?"
    options:
      - "`crane`"
      - "`compose-crane`"
      - "A made-up name, as with `docker run`"
      - "`dock-crane-1`"
    answer: 3
    explain: >-
      Project, service, number. The project's name is the folder's, so two projects can each have a
      `crane` without clashing. You rarely need the full name: `docker
      compose` commands take the service's.
  - type: fill
    q: "Which command stops a project's containers and removes them, with its network?"
    answer: ["docker compose down", "compose down"]
    explain: >-
      `docker compose down`. `docker compose stop` only stops the containers and keeps them. The images
      stay either way.
  - type: choice
    q: "Three services are running. You change one setting of one of them in `compose.yaml` and run `docker compose up -d`. What happens?"
    options:
      - "All three are recreated"
      - "Nothing, until you run `docker compose down`"
      - "That one is recreated, and the other two keep running"
      - "A second copy of that service starts beside the first"
    answer: 2
    explain: >-
      `up` compares the file with what's running and changes only what differs. That's why it's the one
      command for starting the project and for updating it.
cards:
  - id: up-only-changes-what-differs
    section: "Up, and up again"
    front: "What does `docker compose up -d` do when the project is already running?"
    back: "Compares it with `compose.yaml`, recreates the containers of the services that changed, and leaves the rest running."
  - id: up-build
    section: "Up, and up again"
    front: "You edited a script that goes into a service's image. Which command puts it into the running project?"
    accept: ["docker compose up -d --build", "docker compose up --build -d"]
    back: "`docker compose up -d --build`. Plain `up -d` keeps an image that already exists."
  - id: down-vs-stop
    section: "Looking at a project"
    front: "`docker compose stop` or `docker compose down`: what's the difference?"
    back: "`stop` stops the containers and keeps them. `down` removes them and the project's network. Images stay either way."
  - id: project-name
    section: "A project"
    front: "Where does the `hold` in the container name `hold-gauge-1` come from?"
    back: "It's the project's name: the name of the folder `compose.yaml` is in."
lab:
  from: okafor
  task: |-
    Turn the bay's page of commands into one file, and run the bay from it. On Windows, use Git Bash
    (Unit 2.2, module 01).

    This is the page:

    ```bash
    docker run -d --name dash -p 127.0.0.1:8088:80 nginx:1.30-alpine
    docker build -t bay-labels ./labels
    docker run -d --name labels -e ROLL=7 bay-labels
    ```

    1. Run the setup below. It makes `~/meridian/bay-deck`, with the label printer's `Dockerfile` and
       script in `labels`. Stay in `bay-deck`, not in `labels`. Don't run the page's commands.
    2. In `nano` or any editor, write `compose.yaml` there, with two services, `dash` and `labels`, that
       run what the page runs. Let Compose build the `labels` image from its folder and name it itself, so
       `bay-labels` isn't in your file.
    3. Bring it up in the background. If it ends with `port is already allocated` or `address already in
       use`, something on your machine has port 8088: pick another in the file and bring it up again.
    4. Run `docker compose ps --format "{{.Service}} {{.State}} {{.Image}} {{.Ports}}"`, and paste what
       it prints in the first box.
    5. Paste the `labels` service's logs in the second box.
    6. A new roll is in the printer. Change `ROLL` to `8` in the file, bring the project up again, and
       paste the lines that `up` prints about containers in the third box: one service should be left
       alone.
    7. Take the project down, and paste what that prints in the last box.
    8. When the boxes pass, clean up: `docker rmi bay-deck-labels`, then
       `cd ~ && rm -r ~/meridian/bay-deck`.
  setup: |-
    mkdir -p ~/meridian/bay-deck/labels && cd ~/meridian/bay-deck
    printf 'trap "exit 0" TERM\necho "labels: ready, roll $ROLL"\nwhile true; do sleep 1; done\n' > labels/printer.sh
    printf 'FROM alpine:3.24\nCOPY printer.sh .\nCMD ["sh", "printer.sh"]\n' > labels/Dockerfile
  boxes:
    - prompt: "What `docker compose ps` printed, with step 4's `--format`."
      checks:
        - {regex: '^dash running nginx:1\.30-alpine\b', says: "dash, running nginx:1.30-alpine", hint: "Is the service named dash, with the image the page uses?"}
        - {regex: '^dash .*127\.0\.0\.1:\d+->80/tcp', says: "dash's port 80, published on this machine only", hint: "Does the line under ports: start with 127.0.0.1, as on the page?"}
        - {not_contains: "0.0.0.0", says: "Nothing published on every address"}
        - {regex: '^labels running \S*bay-deck-labels\b', says: "labels, running the image Compose built", hint: "Does labels have build: with the folder, and no image: or bay-labels? Is the project's folder bay-deck?"}
      example: |
        dash running nginx:1.30-alpine 127.0.0.1:8088->80/tcp
        labels running bay-deck-labels
    - prompt: "The `labels` service's logs."
      checks:
        - {regex: 'labels: ready, roll 7\s*$', says: "The label printer is ready, with roll 7", hint: "Is ROLL set under the labels service's environment:, and were these logs taken before step 6 changed it?"}
      example: |
        labels-1  | labels: ready, roll 7
    - prompt: "What `up` printed the second time, about containers."
      checks:
        - {regex: 'bay-deck-dash-1\s+Running\b', says: "dash was left running", hint: "Was the project still up, and ROLL the only thing changed? Containers need the names Compose gives them, so no container_name: line."}
        - {regex: 'bay-deck-labels-1\s+(?:Recreated|Started)\b', says: "labels was recreated", hint: "Was the file saved with ROLL changed before up ran again?"}
      example: |
        ✔ Container bay-deck-dash-1   Running                                                0.0s
        ✔ Container bay-deck-labels-1 Started                                                1.0s
    - prompt: "What taking the project down printed."
      checks:
        - {regex: 'bay-deck-dash-1\s+Removed\b', says: "dash's container removed", hint: "stop keeps the containers. Which command removes them?"}
        - {regex: 'bay-deck-labels-1\s+Removed\b', says: "labels' container removed"}
        - {regex: 'bay-deck_default\s+Removed\b', says: "The project's network removed"}
      example: |
        ✔ Container bay-deck-labels-1 Removed                                                1.0s
        ✔ Container bay-deck-dash-1   Removed                                                0.2s
        ✔ Network bay-deck_default    Removed                                                0.1s
comms:
  open:
    - {from: meridian, text: "BAY START-UP · SOURCE: 1 SHEET OF PAPER · LAST SHIFT: dash ON EVERY ADDRESS · labels: NOT STARTED"}
    - {from: okafor, text: "Two containers, three commands, and one person who can type them. That's not a procedure, it's a habit."}
    - {from: okafor, text: "Put the bay in a file. Then the file is what's right, and nobody has to remember."}
  lab_done:
    - {from: meridian, text: "bay-deck · SERVICES: 2 · ROLL CHANGED: labels RECREATED, dash UNTOUCHED · DOWN: NOTHING LEFT RUNNING"}
    - {from: okafor, text: "One command up, one command down, and the printer got its new roll without the dashboard blinking. Take that sheet off the wall."}
  complete:
    - {from: okafor, text: "From now on, if it isn't in the file, the bay doesn't run it."}
---

## One file instead of a page of commands

A `docker run` command says what to run, but only while you're typing it. **Docker Compose reads a
file that describes all the containers an application needs, and makes your machine match it.** **The
file is `compose.yaml`**; `docker-compose.yml` is its older name, and still works.

```yaml
services:
  relay:
    build: ./relay
    ports:
      - "127.0.0.1:9100:8000"
  gauge:
    image: alpine:3.24
    command: ["sleep", "600"]
    environment:
      UNITS: "kPa"
```

**Each entry under `services:` is one service: a name, and how to run its container.** This file has
two, `relay` and `gauge`. What you'd have typed for `docker run` has a line for each part:

| On the command line | In `compose.yaml` |
|---|---|
| `--name gauge` | **the service's name, `gauge:`** |
| the image's name | **`image: alpine:3.24`** |
| `docker build -t NAME ./relay` | **`build: ./relay`, the folder with the `Dockerfile`, instead of `image:`: Compose names the image itself** |
| `-p 127.0.0.1:9100:8000` | **`ports:`, a list, one `"ADDRESS:HOST:CONTAINER"` a line** |
| `-e UNITS=kPa` | **`environment:`, one `NAME: "value"` a line** |
| a command after the image | `command: ["sleep", "600"]` |
| `-d` | on `docker compose up`, not in the file |

## Just enough YAML

`compose.yaml` is written in **YAML, a format for settings that people can read**. Compose needs three
rules:

- **`name: value` is a setting, with a space after the colon.** A group of them is called a
  **mapping**.
- **Indentation says what belongs to what.** What's indented under `gauge:` is `gauge`'s. **Use two
  spaces a level, and never a tab: YAML refuses tabs.** Lines at the same level start in the same
  column.
- **A list has one item a line, each starting with `- `.** `ports:` takes a list, because a service
  can publish several.

**Put quotes around ports, and around values that are numbers.** YAML otherwise decides for itself what
a value is: `VERSION: 1.10` reaches the container as `1.1`, and `CODE: 0123` as `83`. **The quotes are
YAML's, not part of the value: `UNITS: "kPa"` sets `UNITS` to `kPa`.** That's unlike `docker run`'s
`--env-file` (Unit 2.2, module 04), which keeps them.

**When a file is wrong, Compose changes nothing and says what it couldn't read.** A tab gives `found
character that cannot start any token`, with the line's number. A line at the wrong level can give a
puzzling message: with `build:` lined up with `relay:` instead of indented under it, Compose says
`services.build must be a mapping`. **Read `services.build` as "`build`, inside `services`"**: it took
`build` for the name of another service, and a service has to be a mapping of settings.

## A project

**`docker compose` is part of the `docker` command.** **`docker compose version` prints its version, or
`unknown command: docker compose` if you don't have it.** Docker Desktop and OrbStack include it. **If
you installed Ubuntu's `docker.io`, add it with `sudo apt-get install -y docker-compose-v2`.** With
Colima, it's `brew install docker-compose`; then add the lines Homebrew prints to
`~/.docker/config.json`, or `docker` won't find it.

**Compose looks for `compose.yaml` in the folder you're in.** From the wrong folder, it says `no
configuration file provided: not found`.

**`docker compose up -d` starts everything in the file, in the background.** It pulls or builds the
images it doesn't have, makes a network, and starts a container for each service. In a folder called
`hold`:

```text
$ docker compose up -d
 ✔ Network hold_default   Created
 ✔ Container hold-relay-1 Started
 ✔ Container hold-gauge-1 Started
```

**Together they're a project, named after the folder.** **Each container is called
`PROJECT-SERVICE-NUMBER`, `hold-gauge-1`**, an image Compose builds is `PROJECT-SERVICE`,
`hold-relay`, and the network is `PROJECT_default`. So two projects can both have a `gauge`. Leave
`docker run`'s `--name` behind: from now on you use the service's name. The network is module 02's
subject.

## Up, and up again

**Change the file, and run `docker compose up -d` again. Compose compares it with what's running, and
recreates only the services that changed.** **Recreating a container means removing it and making a new
one, with the new settings, under the same name.** A service that changed says `Recreated`, then
`Started`; in a terminal the line is redrawn, so you may only see `Started`. **One that didn't change says
`Running`: it wasn't touched.** So `up` is the command for starting the project *and* for changing it.

**It compares the file, not your code.** **`up` builds an image only if there isn't one yet**, so after
you edit a script that a `Dockerfile` copies in, plain `up -d` says `Running` and keeps the old image.
**`docker compose up -d --build` builds again first**, and recreates the container if the image came
out different.

## Looking at a project

| Command | What it does |
|---|---|
| **`docker compose ps`** | **lists the project's running containers**; `-a` adds stopped ones, and `--format` picks columns, as with `docker ps` |
| **`docker compose logs SERVICE`** | **prints a service's output**; `-f` follows it |
| `docker compose exec SERVICE COMMAND` | runs a command in the running container |
| `docker compose stop` | stops the containers and keeps them |
| **`docker compose down`** | **stops and removes the containers and the project's network** |

**`SERVICE` is the name in the file, `gauge`, not the container's.** With no name, `logs` prints every
service's, each line starting with where it came from. `ps`, `stop` and `down` act on the whole project.

**`down` keeps the images, and the file has the settings, so `up` makes the containers and the network
again.** But they are new containers: **anything a container wrote in its own layer went with it**, as
with `docker rm` (Unit 2.2, module 06). Keeping data is module 03's subject.

**On the real station:** this course is a Compose project. Its `docker-compose.yml` has two services,
`web` and `db`, so on the droplet, in `/opt/orbit-ops`, the containers are `orbit-ops-web-1` and
`orbit-ops-db-1`. A release puts a new version's tag in place and runs `docker compose up -d` for
`web`: that container is recreated, and the database keeps running.

## Try it

```bash
docker compose version
mkdir -p try-compose/note && cd try-compose
printf 'FROM alpine:3.24\nCOPY note.sh .\nCMD ["sh", "note.sh"]\n' > note/Dockerfile
printf 'echo first draft\nsleep 600\n' > note/note.sh
cat > compose.yaml <<'END'
services:
  beacon:
    image: nginx:1.30-alpine
    ports:
      - "127.0.0.1:8090:80"
  note:
    build: ./note
    init: true
END
docker compose up -d
docker compose ps
curl -s http://127.0.0.1:8090/ | grep title
docker compose exec beacon nginx -v
docker compose logs note
printf 'echo second draft\nsleep 600\n' > note/note.sh
docker compose up -d
docker compose logs note
docker compose up -d --build
docker compose logs note
docker compose stop
docker compose ps -a
docker compose down
docker compose ps -a
docker rmi try-compose-note
cd .. && rm -r try-compose
```

`init: true` is `docker run`'s `--init` (Unit 2.3, module 05), so `note` stops at once when asked. If
`curl` prints nothing, nginx is still starting: run it again. After the script changes, plain `up -d`
says `Running` for both, and `logs note` still says `first draft`. With `--build`, `note` is recreated
and says `second draft`, while `beacon` is still `Running`. After `stop`, `ps -a` lists both as
`Exited`; after `down`, it prints only its headings.
