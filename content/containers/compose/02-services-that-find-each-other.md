---
# A lab (#525), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 with Docker Compose v5.8.0, nginx:1.30-alpine and alpine:3.24 (2026-12-28). The lab
# takes the project down before moving services between networks: once no service uses the default
# network, a later `down` no longer removes it. The scanner serves its own page, so an answer shows
# which service gave it.
title: Services that find each other
minutes: 20
story: |
  **Mission log, day 73.** The bay runs from one file now, and Okafor has been reading it. "The hold
  scanner answers anyone who asks," he says. "The dashboard needs it. The label printer doesn't, and
  neither does the rest of the station. It should answer the dashboard and nobody else. And it has no
  business calling out."
quiz:
  - type: choice
    q: "`web` can't reach the gauge: `Connection refused`. What's the fix?"
    code: |-
      services:
        web:
          image: bay-web
          environment:
            GAUGE_URL: "http://gauge:9000/"
        gauge:
          image: bay-gauge
          ports:
            - "127.0.0.1:9000:8000"
    lang: yaml
    options:
      - "Use `http://localhost:9000/`: that's where the gauge is published"
      - "Put both services on a network with `networks:`, since they don't share one"
      - "Remove `127.0.0.1:`, so other containers may connect"
      - "Use `http://gauge:8000/`: between services, it's the port the program listens on"
    answer: 3
    explain: >-
      9000 is the port on your machine. On the project's network, `gauge` is the container itself, and
      its program listens on 8000. They already share the default network: the name was found, and only
      the port was refused. `localhost` inside `web` is `web`.
  - type: choice
    q: "A file has three services and no `networks:` anywhere. Which of them can reach each other by name?"
    options:
      - "None, until each one publishes a port"
      - "All of them: Compose puts every service on the project's default network"
      - "Only services listed next to each other in the file"
      - "All of them, but only by IP address"
    answer: 1
    explain: >-
      Compose makes `PROJECT_default` and puts every service on it, and names work there because it's a
      network made for the project, not Docker's own `bridge`. Publishing is only for reaching a service
      from outside.
  - type: choice
    q: "`shop` is on two networks, `street` and `stock`. `till` is only on `street`, and `shelf` only on `stock`. What happens when `till` asks for `http://shelf/`?"
    options:
      - "It gets the page, passed on by `shop`"
      - "`Connection refused`: `shelf` sees who is asking and says no"
      - "`bad address`: they share no network, so the name isn't known there"
      - "It gets the page, but more slowly"
    answer: 2
    explain: >-
      A service knows only the names on its own networks. `shop` being on both doesn't join them: it can
      talk to each side, and passes nothing across unless its own program does.
  - type: fill
    q: "Which line, under a network's name, stops its services from calling out to the internet?"
    answer: ["internal: true"]
    explain: >-
      `internal: true`. Services on the network still reach each other, but there's no way out to the
      internet, and `ports:` publishes nothing.
  - type: choice
    q: "A service is only on a network with `internal: true`, and has `ports: [\"127.0.0.1:8767:80\"]`. You bring it up with no errors. What does `curl http://127.0.0.1:8767/` get?"
    options:
      - "Nothing: it can't connect, because an internal network publishes no ports"
      - "The page: `ports:` always wins over `networks:`"
      - "The page, but only from another container"
      - "An error from Compose, which refuses to start such a service"
    answer: 0
    explain: >-
      The port is silently not published, and `docker compose ps` shows it: `80/tcp`, with no address and
      no arrow. To publish a service, put it on an ordinary network as well.
cards:
  - id: service-name-is-the-address
    section: "One network, and everyone's name"
    front: "In one Compose project, how does `web` reach a service `gauge` whose program listens on 8000 and is published as 9000?"
    back: "`http://gauge:8000/`: the service's name, and the port inside the container."
  - id: ports-are-for-outside
    section: "Publish only what's asked for from outside"
    front: "When does a service need `ports:`?"
    back: "Only when something outside the project has to reach it, such as your browser. Services reach each other without it."
  - id: separate-networks
    section: "More than one network"
    front: "How do you stop one service in a project from reaching another?"
    back: "Give them no network in common: list each service's `networks:`, and name them in the top-level `networks:`."
  - id: internal-network
    section: "A network with no way out"
    front: "What does `internal: true` on a network do?"
    back: "Its services reach each other but can't call out to the internet, and their `ports:` publish nothing."
lab:
  from: okafor
  task: |-
    Give the hold scanner a network of its own, so that only the dashboard reaches it. On Windows, use
    Git Bash (Unit 2.2, module 01).

    1. Run the setup below. It makes `~/meridian/bay-hold` with the bay's `compose.yaml` and the
       scanner's page. Stay in that folder, and read the file: `dash`, `scanner` and `labels` have no
       networks of their own. Leave two lines as they are: `volumes:` is `docker run`'s `-v` (Unit 2.2,
       module 06), and puts the scanner's page where nginx looks for it; `init: true` is `--init`.
    2. Bring it up in the background. If port 8088 or 8766 is taken, pick another in the file and bring
       it up again. Run `docker compose ps --format "{{.Service}} {{.Networks}} {{.Ports}}"`, and
       paste what it prints in the first box. Then, from inside `labels`, fetch the scanner's page by
       its name, with `wget -qO-`. It answers: that's what has to stop.
    3. Take the project down, **before** you change its networks: the lesson says why.
    4. Edit `compose.yaml` so that:
       - there are two networks, `front` and `hold`, and `hold` has no way out
       - `dash` can reach both of the others by name, `labels` and `scanner` can't reach each other,
         and `scanner` can't call out to the internet
       - `dash` is still published, on `127.0.0.1` only, and `scanner` has no `ports:` any more
    5. Bring it up, run step 2's `ps` command again, and paste what it prints in the second box.
    6. From inside `dash`, fetch the scanner's page by its name. Paste what it prints in the third box.
    7. Do the same from inside `labels`. It fails on purpose. Then run
       `docker network inspect bay-hold_hold --format "{{.Internal}}"`, and paste what both print in the
       last box.
    8. When the boxes pass, clean up: `docker compose down`, then `cd ~ && rm -r ~/meridian/bay-hold`.
  setup: |-
    mkdir -p ~/meridian/bay-hold/scanner && cd ~/meridian/bay-hold
    printf 'hold scanner: ready, run 33 on file\n' > scanner/index.html
    cat > compose.yaml <<'END'
    services:
      dash:
        image: nginx:1.30-alpine
        ports:
          - "127.0.0.1:8088:80"
      scanner:
        image: nginx:1.30-alpine
        ports:
          - "8766:80"
        volumes:
          - ./scanner:/usr/share/nginx/html:ro
      labels:
        image: alpine:3.24
        init: true
        command: ["sleep", "3600"]
    END
  boxes:
    - prompt: "`docker compose ps`, as the bay had it."
      checks:
        - {regex: '^dash bay-hold_default 127\.0\.0\.1:\d+->80/tcp', says: "dash, on the default network, published on this machine only", hint: "Is this from before you changed the file, with step 2's --format?"}
        - {regex: '^labels bay-hold_default\s*$', says: "labels, on the default network"}
        - {regex: '^scanner bay-hold_default .*0\.0\.0\.0:\d+->80/tcp', says: "scanner, on the default network, published on every address"}
      example: |
        dash bay-hold_default 127.0.0.1:8088->80/tcp
        labels bay-hold_default
        scanner bay-hold_default 0.0.0.0:8766->80/tcp, [::]:8766->80/tcp
    - prompt: "`docker compose ps`, with the two networks."
      checks:
        - {regex: '^dash bay-hold_(?:front,bay-hold_hold|hold,bay-hold_front) 127\.0\.0\.1:\d+->80/tcp\s*$', says: "dash, on both networks, still published on this machine only", hint: "Which services does dash have to reach, and on which networks are they? If it shows 80/tcp with no address, see what the lesson says about publishing from an internal network."}
        - {regex: '^labels bay-hold_front\s*$', says: "labels, on front and nothing else", hint: "Which networks does labels list? A service with no list is on the default network."}
        - {regex: '^scanner bay-hold_hold(?: 80/tcp)?\s*$', says: "scanner, on hold and nothing else, published nowhere", hint: "Does scanner still have a ports: list, or a network besides hold?"}
      example: |
        dash bay-hold_front,bay-hold_hold 127.0.0.1:8088->80/tcp
        labels bay-hold_front
        scanner bay-hold_hold 80/tcp
    - prompt: "What `dash` got from the scanner."
      checks:
        - {contains: "hold scanner: ready, run 33 on file", says: "dash reached the scanner by name", hint: "Do dash and scanner share a network? Did you use the service's name, and not the port on your machine?"}
      example: |
        hold scanner: ready, run 33 on file
    - prompt: "What `labels` got, and whether `hold` is internal."
      checks:
        - {contains: "bad address 'scanner'", says: "labels doesn't know the scanner's name", hint: "Was the command run inside labels, and do the two still share a network?"}
        - {not_contains: "hold scanner: ready", says: "labels didn't get the page"}
        - {regex: '^true\s*$', says: "hold has no way out", hint: "Which line under hold:, in the top-level networks:, closes it?"}
      example: |
        wget: bad address 'scanner'
        true
comms:
  open:
    - {from: meridian, text: "bay-hold · SERVICES: 3 · NETWORKS: 1, SHARED BY ALL · scanner: PUBLISHED ON EVERY ADDRESS"}
    - {from: okafor, text: "Anyone on this station can ask that scanner what's in the hold. One of them has a reason to."}
    - {from: okafor, text: "Draw the lines in the file. Who can talk to whom, written down, and enforced."}
  lab_done:
    - {from: meridian, text: "bay-hold · dash → scanner: ANSWERED · labels → scanner: NAME UNKNOWN · hold: INTERNAL · PUBLISHED: dash ONLY"}
    - {from: okafor, text: "The scanner answers one caller and can't call anyone. If something in there ever wants to talk to the outside, it'll have to ask me."}
  complete:
    - {from: okafor, text: "Reach is something you grant. If nobody can say why two things are connected, they shouldn't be."}
---

## One network, and everyone's name

In Unit 2.2 you made a network by hand so that containers could find each other by name. **Compose does
it for you: every service goes on the project's default network, `PROJECT_default`, and reaches the
others by their service names.** This needs no line in the file:

```yaml
services:
  web:
    image: bay-web
  gauge:
    image: bay-gauge
    ports:
      - "127.0.0.1:9000:8000"
```

**From `web`, the gauge is `http://gauge:8000/`: the service's name, and the port its program listens
on inside the container.** The 9000 is only for your machine. `http://gauge:9000/` finds the container,
but nothing listens there: `Connection refused`. And **`localhost` inside a container is that container
itself.**

**To see what a service can reach, ask from inside it**: **`docker compose exec web wget -qO-
http://gauge:8000/`** runs `wget` in `web`'s container and prints the page (Unit 2.2, module 05). A URL
with no port means port 80. `wget` comes with the Alpine images, including `nginx:1.30-alpine`; many
others don't have it.

| What you see | What it means |
|---|---|
| the page | the two share a network, and the port is right |
| **`Connection refused`** | **the name was found, but nothing listens on that port**, or the program is still starting: try again |
| **`bad address 'gauge'`** | **the name isn't known here: they share no network, or `gauge` isn't running** |

## Publish only what's asked for from outside

**`ports:` is for reaching a service from outside the project: your browser, or a web server on the
same machine.** Services don't need it to reach each other. So **most services should have no `ports:`
at all**, and one that needs it starts with `127.0.0.1:` unless every machine should be able to connect
(Unit 2.2, module 05).

**`docker compose ps --format "{{.Service}} {{.Networks}} {{.Ports}}"` prints each service's networks and
ports.** For the file above, in a folder called `yard`, if both images name port 8000:

```text
gauge yard_default 127.0.0.1:9000->8000/tcp
web yard_default 8000/tcp
```

**With an address and an arrow, the port is published. `8000/tcp` alone isn't: it only says which
port the image is meant to use.** A service whose image names no port shows nothing.

## More than one network

On one network, everything reaches everything. **To keep services apart, give the project several
networks, and list for each service the ones it's on:**

```yaml
services:
  web:
    image: bay-web
    networks:
      - deck
      - store
  gauge:
    image: bay-gauge
    networks:
      - store
  printer:
    image: bay-printer
    networks:
      - deck

networks:
  deck:
  store:
```

**Two services reach each other only if they share a network.** Here `web` reaches both. `gauge` and
`printer` share none, so neither knows the other's name. **`web` being on both doesn't join them: it
passes nothing across.**

**Every network a service lists must be named in the top-level `networks:`**, which starts at the left
edge, like `services:`. Only `default` needn't be: Compose makes it. **A name with nothing after its colon, `deck:`, means an ordinary network.**
Leave one out, and Compose stops with `refers to undefined network`. **A service with its own
`networks:` list isn't on the default network any more**, unless the list includes `default`.

**Run `docker compose down` before you move a project's services off the default network.** `down`
removes the networks the file uses *now*, so if you change the file first, the old `PROJECT_default` is
left behind, and you have to remove it with `docker network rm`.

## A network with no way out

An ordinary network lets its containers call out to the internet. **`internal: true` under a network's
name closes it: its services reach each other, and can't call out to the internet.**

```yaml
networks:
  deck:
  store:
    internal: true
```

`gauge`, only on `store`, can now be reached by `web` and can't call out. `web` still can, through
`deck`. Use it for whatever has no reason to call out, such as a database. (It isn't a wall against your
own machine: on Linux, that can still reach the container by its IP address.)

**An internal network publishes nothing either, and Compose doesn't warn you.** If a service is *only*
on an internal network, its `ports:` do nothing: `ps` shows the port with no arrow, and connecting
fails. **A service you publish needs an ordinary network too.**

**On your machine, a network's full name is the project's name, an underscore and the network's name:** in
the folder `yard`, `store` is `yard_store`. That's what `ps` and `docker network ls` show, and **`docker
network inspect yard_store --format "{{.Internal}}"` prints `true` if it's closed.**

**On the real station:** this course's `docker-compose.yml` publishes `web` as `127.0.0.1:5002:8000`,
for the droplet's Nginx, and gives `db` no `ports:` at all. `web` finds it by its service name, set as
`DB_HOST: db`. With only two services, which need each other, it has no `networks:`: the default one
does.

## Try it

```bash
mkdir try-nets && cd try-nets
cat > compose.yaml <<'END'
services:
  web:
    image: nginx:1.30-alpine
    networks:
      - deck
      - store
  gauge:
    image: nginx:1.30-alpine
    ports:
      - "127.0.0.1:8091:80"
    networks:
      - store
  printer:
    image: alpine:3.24
    init: true
    command: ["sleep", "600"]
    networks:
      - deck

networks:
  deck:
  store:
    internal: true
END
docker compose up -d
docker compose ps --format "{{.Service}} {{.Networks}} {{.Ports}}"
docker compose exec web wget -qO- http://gauge/ | grep title
docker compose exec web wget -qO- http://gauge:8091/
docker compose exec printer wget -qO- http://gauge/
docker compose exec printer ping -c 1 -W 2 1.1.1.1
docker compose exec gauge ping -c 1 -W 2 1.1.1.1
curl -s http://127.0.0.1:8091/ || echo "not published"
docker network ls --filter name=try-nets
docker compose down
cd .. && rm -r try-nets
```

`web` gets `gauge`'s page on port 80, and `Connection refused` on 8091, which is only a number for your
machine. `printer` gets `bad address 'gauge'`. `1.1.1.1` is a public address: `printer` reaches it
through `deck`, if your network allows `ping` (`-W 2` waits 2 seconds at most), and `gauge` gets `Network unreachable`. `gauge` lists a
port but is only on `store`, so `ps` shows `80/tcp` with no arrow, and `curl` ends with `not published`.
`docker network ls` shows `try-nets_deck` and `try-nets_store`, and no `try-nets_default`: no service
uses it.
