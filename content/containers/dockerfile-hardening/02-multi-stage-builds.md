---
# A lab (#504), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 with BuildKit and the containerd image store, on alpine:3.24 (2026-12-08). The gauge
# is C with no #include (it declares puts itself), so the setup has no # for zsh to trip on (#429).
# Checks read the Dockerfile's lines and what the containers print, never a size.
title: Multi-stage builds
minutes: 20
story: |
  **Mission log, day 67.** The bay's pressure gauge is a small C program, and its image ships the
  compiler that built it, along with everything the compiler needs. "Anyone who gets into that
  container gets a toolchain for free," says Okafor. "Build with it. Don't ship it."
quiz:
  - type: choice
    q: "This image builds, but `docker run --rm bay-valve` prints nothing and exits. What's wrong?"
    code: |-
      FROM alpine:3.24 AS compile
      RUN apk add --no-cache gcc musl-dev
      COPY valve.c /src/
      RUN gcc -o /opt/valve /src/valve.c
      CMD ["/opt/valve"]

      FROM alpine:3.24
      COPY --from=compile /opt/valve /opt/valve
    lang: dockerfile
    options:
      - "`COPY --from` copies the program but not its permissions, so it can't run"
      - "The `CMD` is in the build stage. The final stage starts fresh from `alpine:3.24`, whose `CMD` is a shell, which exits at once with no terminal"
      - "`gcc` isn't in the final image, so the program can't start"
      - "A Dockerfile with two `FROM` lines builds only the first"
    answer: 1
    explain: >-
      The final stage starts `FROM alpine:3.24`, so it takes nothing from `compile` except the file
      it copies: no `CMD`, `ENV` or `WORKDIR`. It needs a `CMD` of its own. The compiled program runs
      without `gcc`, which is only needed to build it, and `COPY --from` keeps the file's permissions.
  - type: choice
    q: "A Dockerfile has three stages, `deps`, `build` and a last one with no name. What does `docker build -t app .` put in the image `app`?"
    options:
      - "Every stage's layers, one after the other"
      - "The first stage's, because it's the one the others depend on"
      - "The `build` stage's, because it has a name"
      - "Only the last stage's layers: its `FROM` image and what it copied or ran"
    answer: 3
    explain: >-
      With no `--target`, the image is the last stage. The earlier stages are only used while
      building: what the last stage copies from them comes along, and the rest stays behind, in the
      build cache on the machine that built it.
  - type: fill
    q: "Which `docker build` flag builds the image up to a named stage, and makes that stage the image?"
    answer: ["--target"]
    explain: >-
      `docker build --target build -t app:build .` stops at the stage named `build`, and that stage
      becomes the image: handy for a test or development image with the tools the final one leaves out.
  - type: choice
    q: "This course's `Dockerfile` has stages `pyodide`, `base`, `dev` and `prod`, and the release builds it with no `--target`. Why must `prod` stay the last stage?"
    options:
      - "A build with no `--target` makes the last stage the image, so if `dev` were last, production would ship the test tools"
      - "Stages must be listed alphabetically"
      - "`prod` is the only stage the registry accepts"
      - "The last stage is built first, so it's the fastest"
    answer: 0
    explain: >-
      The release, CI and a plain `docker build .` all build the last stage. The development stack
      asks for `dev` by name, with a target, so it doesn't depend on the order. The file's first line
      warns about exactly this.
  - type: choice
    q: "After the two-stage build, you change one line of `gauge.c` and build again. Which steps run again?"
    options:
      - "All of them: any change rebuilds every stage"
      - "Only the final stage's, because the build stage is finished"
      - "From `COPY gauge.c .` on, in the build stage, then the final stage's `COPY --from=build`; `apk add` is reused"
      - "None: multi-stage builds can't use the cache"
    answer: 2
    explain: >-
      Each stage is cached as in Unit 2.2 module 08: the steps above the changed `COPY` are reused,
      and every step after it runs. The final stage's `COPY --from=build` copies a changed file, so it
      runs too.
cards:
  - id: last-stage-ships
    section: "One Dockerfile, several stages"
    front: "In a multi-stage Dockerfile, which stage is the image `docker build` makes?"
    back: "The last one, unless `--target` names another. Earlier stages' layers don't ship."
  - id: copy-from
    section: "Copying from a stage"
    front: "How does a stage take a file from an earlier stage called `build`?"
    back: "`COPY --from=build /path/in/build /path/here`."
    accept: ["COPY --from=build"]
  - id: target
    section: "Building one stage"
    front: "How do you build only up to the stage named `build`, as its own image?"
    back: "`docker build --target build -t NAME:TAG .`"
  - id: stages-start-fresh
    section: "Copying from a stage"
    front: "A stage starts `FROM alpine:3.24` below a stage called `build`. What does it take from `build`?"
    back: "Nothing but the files it copies with `COPY --from`: no `CMD`, `ENV` or `WORKDIR`. Give the final stage its own."
lab:
  from: okafor
  task: |-
    Keep the compiler out of the gauge's image. On Windows, use Git Bash with
    `export MSYS_NO_PATHCONV=1` (Unit 2.2, module 01).

    1. Run the setup below. It makes `~/meridian/bay-gauge` with the gauge's `gauge.c` and a one-stage
       `Dockerfile` that installs `gcc` with `apk` (*One Dockerfile, several stages*), compiles the gauge
       to `/usr/local/bin/gauge`, and runs it. Stay in that folder.
    2. Build it as `bay-gauge:single`. Then run
       `docker run --rm bay-gauge:single sh -c 'gauge && ls /usr/bin/gcc'`, and paste what it prints in
       the first box.
    3. In `nano` or any editor, make the `Dockerfile` two stages:
       1. Name the first stage `build` (`FROM alpine:3.24 AS build`). Delete its `CMD` line, since the
          final stage will say what to run, and leave its other lines as they are.
       2. Below it, start a second stage `FROM alpine:3.24` that copies `/usr/local/bin/gauge` from
          `build` to the same path, and runs `gauge` as its `CMD`.

       Paste the whole `Dockerfile` in the second box.
    4. Build it as `bay-gauge:multi`, and watch the build: the `build` stage's steps say `CACHED`,
       reused from `bay-gauge:single` (*The cache, stage by stage*). Run `docker run --rm bay-gauge:multi`,
       then `docker run --rm bay-gauge:multi ls /usr/bin/gcc`, and paste what both print in the third
       box. The `ls` should fail with `No such file or directory`: that's the compiler not being there.
    5. Build the first stage alone, as `bay-gauge:build`, with `--target`. Run
       `docker run --rm bay-gauge:build ls /usr/bin/gcc`, then
       `docker images bay-gauge --format "{{.Tag}} {{.Size}}"`, and paste what both print in the last
       box. `build` is as big as `single`, since it's the same steps, compiler and all; `multi` is a
       few MB.
    6. When the boxes pass, clean up: `docker rmi bay-gauge:single bay-gauge:multi bay-gauge:build`,
       then `cd ~ && rm -r ~/meridian/bay-gauge`.
  setup: |-
    mkdir -p ~/meridian/bay-gauge && cd ~/meridian/bay-gauge
    printf 'int puts(const char *s);\n\nint main(void) {\n    puts("gauge: hull pressure nominal");\n    return 0;\n}\n' > gauge.c
    printf 'FROM alpine:3.24\nRUN apk add --no-cache gcc musl-dev\nWORKDIR /src\nCOPY gauge.c .\nRUN gcc -O2 -o /usr/local/bin/gauge gauge.c\nCMD ["gauge"]\n' > Dockerfile
  boxes:
    - prompt: "What the one-stage image printed."
      checks:
        - {regex: '^gauge: hull pressure nominal\s*$', says: "The gauge runs", hint: "Was it bay-gauge:single, built from the setup's Dockerfile?"}
        - {regex: '^/usr/bin/gcc\s*$', says: "and the compiler ships with it", hint: "Was it ls /usr/bin/gcc, inside sh -c with gauge &&? On Windows, was MSYS_NO_PATHCONV=1 exported?"}
      example: |
        gauge: hull pressure nominal
        /usr/bin/gcc
    - prompt: "The two-stage `Dockerfile`."
      checks:
        - {regex: '(?i)^FROM\s+alpine:3\.24\s+AS\s+build\s*$', says: "The first stage is named build", hint: "Is it FROM alpine:3.24 AS build, on one line?"}
        - {regex: '(?i)^RUN\s+gcc\s', says: "It still compiles the gauge"}
        - {regex: '(?i)^FROM\s+alpine:3\.24(?:\s+AS\s+[\w.-]+)?\s*$(?![\s\S]*^RUN[^\n]*apk)', says: "A second stage from alpine:3.24, with no apk add in it", hint: "Is the second FROM below every line of the build stage, and does it install nothing?"}
        - {regex: '(?i)^COPY\s+--from=build\s+/usr/local/bin/gauge\s+/usr/local/bin(?:/gauge)?/?\s*$', says: "The final stage copies the gauge from build", hint: "COPY --from=build, then the path in build, then the path here."}
        - {regex: '(?i)COPY\s+--from=build[\s\S]*^CMD\s+(?:\[\s*"(?:/usr/local/bin/)?gauge"\s*\]|(?:/usr/local/bin/)?gauge)\s*$', says: "The final stage has its own CMD", hint: "A stage takes nothing from the one before but the files it copies. Does the second stage say what to run?"}
      example: |
        FROM alpine:3.24 AS build
        RUN apk add --no-cache gcc musl-dev
        WORKDIR /src
        COPY gauge.c .
        RUN gcc -O2 -o /usr/local/bin/gauge gauge.c

        FROM alpine:3.24
        COPY --from=build /usr/local/bin/gauge /usr/local/bin/gauge
        CMD ["gauge"]
    - prompt: "What `bay-gauge:multi` printed, on its own and with `ls`."
      checks:
        - {regex: '^gauge: hull pressure nominal\s*$', says: "The two-stage image runs the gauge by itself", hint: "Does the final stage have a CMD of its own that runs gauge? Rebuild after adding it."}
        - {regex: "/usr/bin/gcc.*No such file or directory", says: "and has no compiler", hint: "Was it bay-gauge:multi, rebuilt from the two-stage Dockerfile?"}
      example: |
        gauge: hull pressure nominal
        ls: /usr/bin/gcc: No such file or directory
    - prompt: "What `bay-gauge:build` printed, and `docker images bay-gauge`."
      checks:
        - {regex: '^/usr/bin/gcc\s*$', says: "The build stage, built alone, has the compiler", hint: "Was it --target build, with -t bay-gauge:build?"}
        - {regex: '^build \d', says: "bay-gauge:build is listed"}
        - {regex: '^multi \d', says: "bay-gauge:multi is listed"}
        - {regex: '^single \d', says: "bay-gauge:single is listed"}
      example: |
        /usr/bin/gcc
        multi 13.6MB
        build 257MB
        single 257MB
comms:
  open:
    - {from: meridian, text: "bay-gauge · PROGRAM: 1 FILE · ALSO SHIPPED: gcc, musl-dev"}
    - {from: okafor, text: "The gauge is one small program. The image carries the whole workshop that made it."}
    - {from: okafor, text: "Build it with the compiler. Ship it without."}
  lab_done:
    - {from: meridian, text: "bay-gauge:multi · gauge: NOMINAL · gcc: ABSENT · bay-gauge:build: KEPT FOR BUILDS"}
    - {from: okafor, text: "Same gauge, none of the workshop. That's the one the bay runs."}
  complete:
    - {from: okafor, text: "Build in one room, ship from another, and carry across only what you mean to."}
---

## One Dockerfile, several stages

**Every `FROM` starts a new stage, and `FROM IMAGE AS NAME` names it.** **A build with no `--target`
makes the last stage the image; the stages above it are used while building, and their layers don't
ship.** So one stage can install a compiler and build the program, and the last stage starts again
from a small image and takes only the result. Module 01's sizes are the reason: a compiler and its
libraries are a large layer, and the program it makes is a few kilobytes.

**A stage can also start from an earlier stage**, `FROM build AS test`: it begins as a copy of that
stage, files and settings, as if `build` were an image.

The setup's first stage installs the compiler with **`apk add`, Alpine's package manager, as `apt-get
install` is Debian's** (module 01). **Its `--no-cache` is apk's own flag: it keeps no package lists in
the image, as `rm -rf /var/lib/apt/lists/*` does. It isn't Docker's `--no-cache`, and the build cache
still works.** `musl-dev` is the C library's headers, which `gcc` needs to build anything.

## Copying from a stage

**`COPY --from=NAME SOURCE DEST` copies a file or folder from the stage `NAME` into this one**, as
`COPY` copies from the build context. The path after the name is inside that stage. `--from` also
takes an image's name, `COPY --from=alpine:3.24 /etc/alpine-release .`, which pulls it if needed.

**A stage that starts `FROM` an image takes nothing from the stages above it except the files it
copies**: no `CMD`, `ENV`, `WORKDIR` or `USER`. `COPY --from` keeps a file's permissions, so a program
copied across still runs. A final stage that starts `FROM alpine:3.24` has Alpine's own `CMD`, a shell, so **give the
final stage its own `CMD`**. With no terminal, a container whose command is a bare shell exits at once
and prints nothing.

## Building one stage

**`docker build --target NAME` stops at the stage `NAME`, and that stage becomes the image.** It's
how one `Dockerfile` makes a development or test image with the tools the shipped one leaves out.
**BuildKit builds only the stages the target needs**, and skips the rest; the older builder builds
every stage from the top of the file down to the target, needed or not.

In BuildKit's output, each step is labelled with its stage: `[build 2/5] RUN apk add …` is the
`build` stage's second step of five, and **a stage with no name is called `stage-` and its place in
the file**, counting every stage from `stage-0` at the top: the gauge's final stage is `stage-1`.

**On the real station:** this course's `Dockerfile` has four stages. `pyodide` downloads and checks
Pyodide, and `base` takes only its files with `COPY --from=pyodide /pyodide /opt/pyodide`. `dev` adds
the test tools, and the development setup builds the `dev` stage by name (Unit 2.4 shows where). `prod`
comes last, and the file's first line says why: **an untargeted build makes the last stage, so if
`dev` ever ended up last, production would ship `pytest`.**

## The cache, stage by stage

**Each stage is cached as one Dockerfile was in Unit 2.2 module 08**: a step is reused if it and every
step above it in that stage are the same. Change `gauge.c`, and the build stage reuses `apk add` and
runs from `COPY gauge.c .` on; the final stage's `COPY --from=build` then runs too, since the file it
copies changed. **A stage with the same lines as one you've built before is reused from the cache**,
even in another `Dockerfile`: the one-stage gauge's steps are cached when you build the two-stage one.
In a terminal BuildKit shows them as `=> CACHED [build 2/5] RUN apk add …`.

## Try it

```bash
printf 'FROM alpine:3.24 AS notes\nRUN echo "stage one wrote this" > /note.txt\nRUN echo "and this stays behind" > /scratch.txt\n\nFROM alpine:3.24\nCOPY --from=notes /note.txt /note.txt\nCMD ["cat", "/note.txt"]\n' | docker build -q -t try-stages -
docker run --rm try-stages
docker run --rm try-stages ls /
printf 'FROM alpine:3.24 AS notes\nRUN echo "stage one wrote this" > /note.txt\nRUN echo "and this stays behind" > /scratch.txt\n\nFROM alpine:3.24\nCOPY --from=notes /note.txt /note.txt\nCMD ["cat", "/note.txt"]\n' | docker build -q --target notes -t try-stages:notes -
docker run --rm try-stages:notes ls /
docker rmi try-stages try-stages:notes
```

As in module 01, `-q` prints only the new image's ID and `-` reads the `Dockerfile` from the pipe.
The first run prints `stage one wrote this`. The final image's `/` has `note.txt` but no
`scratch.txt`: only what was copied came across. Built with `--target notes`, the image is the first
stage, and its `/` has both files. Its `CMD` is Alpine's shell, since the `CMD` was in the final stage.
