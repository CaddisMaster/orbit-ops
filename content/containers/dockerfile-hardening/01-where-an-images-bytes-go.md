---
# A lab (#503), like every Docker module. Every output quoted here is from a real run on Docker
# Engine 29.10.0 with BuildKit and the containerd image store, on python:3.14.10-slim,
# python:3.14.10-alpine and alpine:3.24 (2026-12-08). The base images' compressed sizes are the
# registry's layer sizes for linux/amd64 and linux/arm64 that day. Checks read the instructions
# docker history prints, never a size: sizes differ by machine, architecture and image store.
title: Where an image's bytes go
minutes: 20
story: |
  **Mission log, day 66.** The cargo inspector's report is in, and the bay's images are on it: too
  big, running as root, carrying tools nobody uses. The cutter is first on the list. "Before anyone
  changes a line," says Okafor, "I want to know where the bytes went."
quiz:
  - type: choice
    q: "The bay's firmware image is 300 MB bigger than the firmware itself, though the archive is deleted. Why, and what fixes it?"
    code: |-
      FROM python:3.14.10-slim
      WORKDIR /fw
      RUN python -c "import urllib.request; urllib.request.urlretrieve('http://203.0.113.20/fw.tar', 'fw.tar')"
      RUN tar -xf fw.tar
      RUN rm fw.tar
    lang: dockerfile
    options:
      - "`rm` didn't run: a `RUN` can't delete what another `RUN` made"
      - "The build cache keeps a copy of `fw.tar`: build with `--no-cache`"
      - "Each `RUN` is a layer, and the download's layer still holds `fw.tar`: download, unpack and delete in one `RUN`, joined with `&&`"
      - "`tar -xf` doubles the size: use `tar -xzf`"
    answer: 2
    explain: >-
      Layers only add. `rm fw.tar` makes a new layer that hides the file, but the layer below still
      has every byte of it, and every pull downloads it. Deleted in the same `RUN` that made it, the
      file never reaches a layer at all. The build cache is on the machine that builds, not in the
      image.
  - type: choice
    q: "`docker images` shows `DISK USAGE 324MB` and `CONTENT SIZE 104MB` for one image. What does a `docker pull` of it download?"
    options:
      - "About 104 MB: the content size is the layers compressed, as the registry sends them"
      - "324 MB: the disk usage is what's sent"
      - "428 MB: both together"
      - "Nothing, if the image was built on this machine"
    answer: 0
    explain: >-
      Content size is the compressed layers, the bytes a pull moves. Disk usage is the space the
      image takes on this machine, and on the containerd store it already counts the compressed
      layers, so adding the two counts them twice. Compare one image with another using the same
      column on the same machine.
  - type: choice
    q: "Your Python service moves from `python:3.14.10-slim` to `python:3.14.10-alpine` to save space. The build now takes ten minutes and the image is bigger. What happened?"
    options:
      - "Alpine images can't use `pip`"
      - "Alpine's C library is musl, not glibc: a package with compiled code and no wheel built for musl is compiled from source, which needs a compiler in the image"
      - "`-alpine` images aren't compressed"
      - "Alpine is an older Python than 3.14.10"
    answer: 1
    explain: >-
      Most Python wheels with compiled code are built for glibc, which Debian has. On musl, pip
      falls back to building from source, so the image needs compilers and headers and the build
      slows down. `-slim` is the usual choice for Python; Alpine's size pays off for small tools that
      install nothing compiled.
  - type: fill
    q: "Which `apt-get install` flag leaves out the packages a package only recommends?"
    answer: ["--no-install-recommends"]
    explain: >-
      `apt-get install -y --no-install-recommends PACKAGE` installs what the package needs and
      nothing it only recommends. Without it, apt installs the recommended ones too, and they can
      outweigh what you asked for.
  - type: choice
    q: "For a small Python script on `python:3.14.10-slim`, which layers does `docker history` show holding most of the image?"
    options:
      - "The `COPY` of the script"
      - "The `CMD` line"
      - "The `WORKDIR`"
      - "The base image's own layers, below your instructions"
    answer: 3
    explain: >-
      A script is kilobytes; Debian and Python are well over a hundred megabytes unpacked. That's why
      choosing the base image is the biggest single size decision, and `CMD` and `ENV` layers are
      `0B`: they only record a setting.
cards:
  - id: deleted-later-still-ships
    section: "Deleted isn't gone"
    front: "A `RUN` downloads a file and a later `RUN rm` deletes it. Is it in the image?"
    back: "Yes: its bytes stay in the first `RUN`'s layer, hidden. Make it, use it and delete it in one `RUN`, joined with `&&`."
  - id: apt-in-one-run
    section: "Deleted isn't gone"
    front: "How should a Debian-based Dockerfile install a package so the image stays small?"
    back: "One `RUN`: `apt-get update && apt-get install -y --no-install-recommends PKG && rm -rf /var/lib/apt/lists/*`."
  - id: content-size-vs-disk-usage
    section: "How big an image is"
    front: "`docker images` shows CONTENT SIZE and DISK USAGE. Which is what a pull downloads?"
    back: "CONTENT SIZE: the layers compressed. DISK USAGE is the image unpacked on this machine."
  - id: slim-vs-alpine
    section: "Choosing a base image"
    front: "Why is `-slim`, not `-alpine`, the usual base for a Python app?"
    back: "Alpine uses musl, not glibc, so packages with compiled code often have no wheel for it and are built from source, with compilers in the image."
lab:
  from: okafor
  task: |-
    Find the cutter image's dead weight, then build it without it. On Windows, use Git Bash with
    `export MSYS_NO_PATHCONV=1` (Unit 2.2, module 01), or Git Bash turns `/tmp/…` into a Windows path.

    1. Run the setup below. It makes `~/meridian/bay-cutter` with the cutter's `cutter.py` and the
       bay's `Dockerfile`. Stay in that folder. Read the `Dockerfile`: its build makes a 60 MB
       calibration archive, keeps a 12-character fingerprint of it in `calibration.id`, and deletes the
       archive.
    2. Build it as `bay-cutter:fat`: `docker build -t bay-cutter:fat .`
    3. Check the archive is gone from the image: `docker run --rm bay-cutter:fat ls /tmp/calibration.bin`.
       Paste what it prints in the first box.
    4. Run `docker history --no-trunc bay-cutter:fat --format "{{.Size}} {{.CreatedBy}}"`, and paste what
       it prints in the second box. Find the layer that still holds the archive.
    5. In `nano` or any editor, join the `Dockerfile`'s three `RUN` lines into one `RUN` with `&&`, in
       the same order, leaving the other lines as they are. Build it as `bay-cutter:trim`, then run
       step 4's command on `bay-cutter:trim`, and paste what it prints in the third box.
    6. Run `docker run --rm bay-cutter:trim`, then `docker images bay-cutter --format "{{.Tag}} {{.Size}}"`,
       and paste what both print in the last box.
    7. When the boxes pass, clean up: `docker rmi bay-cutter:fat bay-cutter:trim`, then
       `cd ~ && rm -r ~/meridian/bay-cutter`.
  setup: |-
    mkdir -p ~/meridian/bay-cutter && cd ~/meridian/bay-cutter
    printf 'print("cutter: ready, calibration", open("calibration.id").read().strip())\n' > cutter.py
    printf 'FROM python:3.14.10-slim\nWORKDIR /app\nRUN head -c 60000000 /dev/urandom > /tmp/calibration.bin\nRUN sha256sum /tmp/calibration.bin | cut -c1-12 > calibration.id\nRUN rm /tmp/calibration.bin\nCOPY cutter.py .\nCMD ["python", "cutter.py"]\n' > Dockerfile
  boxes:
    - prompt: "What `ls /tmp/calibration.bin` printed in `bay-cutter:fat`."
      checks:
        - {regex: "(?i)/tmp/calibration\\.bin.*No such file or directory", says: "The archive isn't in the running image", hint: "Was it bay-cutter:fat, built from the setup's Dockerfile? On Windows, was MSYS_NO_PATHCONV=1 exported first?"}
      example: |
        ls: cannot access '/tmp/calibration.bin': No such file or directory
    - prompt: "`bay-cutter:fat`'s history, with sizes."
      checks:
        - {regex: '^\S+ (?:RUN )?/bin/sh -c head -c 60000000 /dev/urandom > /tmp/calibration\.bin(?: # buildkit)?\s*$', says: "The archive's own layer, made by a RUN of its own", hint: "Was it --no-trunc with the --format the step gives, on bay-cutter:fat?"}
        - {regex: '^\S+ (?:RUN )?/bin/sh -c rm /tmp/calibration\.bin(?: # buildkit)?\s*$', says: "The rm in a later layer of its own"}
        - {regex: 'CMD \["python" "cutter\.py"\]', says: "The cutter's CMD at the top"}
      example: |
        0B CMD ["python" "cutter.py"]
        12.3kB COPY cutter.py . # buildkit
        8.19kB RUN /bin/sh -c rm /tmp/calibration.bin # buildkit
        12.3kB RUN /bin/sh -c sha256sum /tmp/calibration.bin | cut -c1-12 > calibration.id # buildkit
        60MB RUN /bin/sh -c head -c 60000000 /dev/urandom > /tmp/calibration.bin # buildkit
        8.19kB WORKDIR /app
        0B CMD ["python3"]
        16.4kB RUN /bin/sh -c set -eux;  for src in idle3 pip3 pydoc3 python3 python3-config; do   dst="$(echo "$src" | tr -d 3)";   [ -s "/usr/local/bin/$src" ];   [ ! -e "/usr/local/bin/$dst" ];   ln -svT "$src" "/usr/local/bin/$dst";  done # buildkit
        45.4MB RUN /bin/sh -c set -eux;   savedAptMark="$(apt-mark showmanual)";  apt-get update;  apt-get install -y --no-install-recommends   dpkg-dev   g++   gcc   gnupg   libbluetooth-dev   libbz2-dev   libc6-dev   libdb-dev   libffi-dev   libgdbm-dev   liblzma-dev   libncursesw5-dev   libreadline-dev   libsqlite3-dev   libssl-dev   libzstd-dev   make   tk-dev   uuid-dev   wget   xz-utils   zlib1g-dev  ;   wget -O python.tar.xz "https://www.python.org/ftp/python/${PYTHON_VERSION%%[a-z]*}/Python-$PYTHON_VERSION.tar.xz";  echo "$PYTHON_SHA256 *python.tar.xz" | sha256sum -c -;  mkdir -p /usr/src/python;  tar --extract --directory /usr/src/python --strip-components=1 --file python.tar.xz;  rm python.tar.xz;   cd /usr/src/python;  gnuArch="$(dpkg-architecture --query DEB_BUILD_GNU_TYPE)";  ./configure   --build="$gnuArch"   --enable-loadable-sqlite-extensions   --enable-optimizations   --enable-option-checking=fatal   --enable-shared   $(test "${gnuArch%%-*}" != 'riscv64' && echo '--with-lto')   --with-ensurepip  ;  nproc="$(nproc)";  EXTRA_CFLAGS="$(dpkg-buildflags --get CFLAGS)";  LDFLAGS="$(dpkg-buildflags --get LDFLAGS)";  LDFLAGS="${LDFLAGS:-} -Wl,--strip-all";  arch="$(dpkg --print-architecture)"; arch="${arch##*-}";  case "$arch" in   amd64|arm64)    EXTRA_CFLAGS="${EXTRA_CFLAGS:-} -fno-omit-frame-pointer -mno-omit-leaf-frame-pointer";    ;;   i386)    ;;   *)    EXTRA_CFLAGS="${EXTRA_CFLAGS:-} -fno-omit-frame-pointer";    ;;  esac;  make -j "$nproc"   "EXTRA_CFLAGS=${EXTRA_CFLAGS:-}"   "LDFLAGS=${LDFLAGS:-}"  ;  rm python;  make -j "$nproc"   "EXTRA_CFLAGS=${EXTRA_CFLAGS:-}"   "LDFLAGS=${LDFLAGS:-} -Wl,-rpath='\$\$ORIGIN/../lib'"   python  ;  make install;   cd /;  rm -rf /usr/src/python;   find /usr/local -depth   \(    \( -type d -a \( -name test -o -name tests -o -name idle_test \) \)    -o \( -type f -a \( -name '*.pyc' -o -name '*.pyo' -o -name 'libpython*.a' \) \)   \) -exec rm -rf '{}' +  ;   ldconfig;   apt-mark auto '.*' > /dev/null;  apt-mark manual $savedAptMark;  find /usr/local -type f -executable -not \( -name '*tkinter*' \) -exec ldd '{}' ';'   | awk '/=>/ { so = $(NF-1); if (index(so, "/usr/local/") == 1) { next }; gsub("^/(usr/)?", "", so); printf "*%s\n", so }'   | sort -u   | xargs -rt dpkg-query --search   | awk 'sub(":$", "", $1) { print $1 }'   | sort -u   | xargs -r apt-mark manual  ;  apt-get purge -y --auto-remove -o APT::AutoRemove::RecommendsImportant=false;  apt-get dist-clean;   export PYTHONDONTWRITEBYTECODE=1;  python3 --version;  pip3 --version # buildkit
        0B ENV PYTHON_SHA256=de414a57119abef52784d8993e341d53aed635fc2b05c2607d9f98a2c5b72032
        0B ENV PYTHON_VERSION=3.14.10
        4.98MB RUN /bin/sh -c set -eux;  apt-get update;  apt-get install -y --no-install-recommends   ca-certificates   netbase   tzdata  ;  apt-get dist-clean # buildkit
        0B ENV LANG=C.UTF-8
        0B ENV PATH=/usr/local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
        110MB # debian.sh --arch 'arm64' out/ 'trixie' '@1795392000'
    - prompt: "`bay-cutter:trim`'s history, with sizes."
      checks:
        - {regex: '^\S+ (?:RUN )?/bin/sh -c head -c 60000000 /dev/urandom > /tmp/calibration\.bin +&& +sha256sum /tmp/calibration\.bin \| cut -c1-12 > calibration\.id +&& +rm /tmp/calibration\.bin(?: # buildkit)?\s*$', says: "Make, fingerprint and delete the archive in one RUN, joined with &&", hint: "Is it one RUN, the three commands in the setup's order, with && between each?"}
        - {not_contains: "/bin/sh -c rm /tmp/calibration.bin", says: "No rm in a layer of its own", hint: "Was the image rebuilt as bay-cutter:trim after editing, and is it trim's history?"}
      example: |
        0B CMD ["python" "cutter.py"]
        12.3kB COPY cutter.py . # buildkit
        12.3kB RUN /bin/sh -c head -c 60000000 /dev/urandom > /tmp/calibration.bin && sha256sum /tmp/calibration.bin | cut -c1-12 > calibration.id && rm /tmp/calibration.bin # buildkit
        8.19kB WORKDIR /app
        0B CMD ["python3"]
        16.4kB RUN /bin/sh -c set -eux;  for src in idle3 pip3 pydoc3 python3 python3-config; do   dst="$(echo "$src" | tr -d 3)";   [ -s "/usr/local/bin/$src" ];   [ ! -e "/usr/local/bin/$dst" ];   ln -svT "$src" "/usr/local/bin/$dst";  done # buildkit
        45.4MB RUN /bin/sh -c set -eux;   savedAptMark="$(apt-mark showmanual)";  apt-get update;  apt-get install -y --no-install-recommends   dpkg-dev   g++   gcc   gnupg   libbluetooth-dev   libbz2-dev   libc6-dev   libdb-dev   libffi-dev   libgdbm-dev   liblzma-dev   libncursesw5-dev   libreadline-dev   libsqlite3-dev   libssl-dev   libzstd-dev   make   tk-dev   uuid-dev   wget   xz-utils   zlib1g-dev  ;   wget -O python.tar.xz "https://www.python.org/ftp/python/${PYTHON_VERSION%%[a-z]*}/Python-$PYTHON_VERSION.tar.xz";  echo "$PYTHON_SHA256 *python.tar.xz" | sha256sum -c -;  mkdir -p /usr/src/python;  tar --extract --directory /usr/src/python --strip-components=1 --file python.tar.xz;  rm python.tar.xz;   cd /usr/src/python;  gnuArch="$(dpkg-architecture --query DEB_BUILD_GNU_TYPE)";  ./configure   --build="$gnuArch"   --enable-loadable-sqlite-extensions   --enable-optimizations   --enable-option-checking=fatal   --enable-shared   $(test "${gnuArch%%-*}" != 'riscv64' && echo '--with-lto')   --with-ensurepip  ;  nproc="$(nproc)";  EXTRA_CFLAGS="$(dpkg-buildflags --get CFLAGS)";  LDFLAGS="$(dpkg-buildflags --get LDFLAGS)";  LDFLAGS="${LDFLAGS:-} -Wl,--strip-all";  arch="$(dpkg --print-architecture)"; arch="${arch##*-}";  case "$arch" in   amd64|arm64)    EXTRA_CFLAGS="${EXTRA_CFLAGS:-} -fno-omit-frame-pointer -mno-omit-leaf-frame-pointer";    ;;   i386)    ;;   *)    EXTRA_CFLAGS="${EXTRA_CFLAGS:-} -fno-omit-frame-pointer";    ;;  esac;  make -j "$nproc"   "EXTRA_CFLAGS=${EXTRA_CFLAGS:-}"   "LDFLAGS=${LDFLAGS:-}"  ;  rm python;  make -j "$nproc"   "EXTRA_CFLAGS=${EXTRA_CFLAGS:-}"   "LDFLAGS=${LDFLAGS:-} -Wl,-rpath='\$\$ORIGIN/../lib'"   python  ;  make install;   cd /;  rm -rf /usr/src/python;   find /usr/local -depth   \(    \( -type d -a \( -name test -o -name tests -o -name idle_test \) \)    -o \( -type f -a \( -name '*.pyc' -o -name '*.pyo' -o -name 'libpython*.a' \) \)   \) -exec rm -rf '{}' +  ;   ldconfig;   apt-mark auto '.*' > /dev/null;  apt-mark manual $savedAptMark;  find /usr/local -type f -executable -not \( -name '*tkinter*' \) -exec ldd '{}' ';'   | awk '/=>/ { so = $(NF-1); if (index(so, "/usr/local/") == 1) { next }; gsub("^/(usr/)?", "", so); printf "*%s\n", so }'   | sort -u   | xargs -rt dpkg-query --search   | awk 'sub(":$", "", $1) { print $1 }'   | sort -u   | xargs -r apt-mark manual  ;  apt-get purge -y --auto-remove -o APT::AutoRemove::RecommendsImportant=false;  apt-get dist-clean;   export PYTHONDONTWRITEBYTECODE=1;  python3 --version;  pip3 --version # buildkit
        0B ENV PYTHON_SHA256=de414a57119abef52784d8993e341d53aed635fc2b05c2607d9f98a2c5b72032
        0B ENV PYTHON_VERSION=3.14.10
        4.98MB RUN /bin/sh -c set -eux;  apt-get update;  apt-get install -y --no-install-recommends   ca-certificates   netbase   tzdata  ;  apt-get dist-clean # buildkit
        0B ENV LANG=C.UTF-8
        0B ENV PATH=/usr/local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
        110MB # debian.sh --arch 'arm64' out/ 'trixie' '@1795392000'
    - prompt: "What the trimmed cutter printed, and `docker images bay-cutter`."
      checks:
        - {regex: '^cutter: ready, calibration [0-9a-f]{12}\s*$', says: "The trimmed cutter still has its calibration fingerprint", hint: "Does the joined RUN still write calibration.id before the rm?"}
        - {regex: '^fat \d', says: "bay-cutter:fat, with its size"}
        - {regex: '^trim \d', says: "bay-cutter:trim, with its size", hint: "Was --format \"{{.Tag}} {{.Size}}\" given, and both images built?"}
      example: |
        cutter: ready, calibration 82198190d538
        trim 204MB
        fat 324MB
comms:
  open:
    - {from: meridian, text: "CARGO INSPECTION · BAY IMAGES FLAGGED · bay-cutter: OVERSIZE · RUNS AS: root · UNUSED TOOLS: YES"}
    - {from: okafor, text: "The inspector wants our images small, pinned and locked down. We start with small."}
    - {from: okafor, text: "The cutter needs a 12-character fingerprint. Find out why it ships a whole archive."}
  lab_done:
    - {from: meridian, text: "bay-cutter · CALIBRATION ARCHIVE: 60 MB · fat: SHIPPED IN ITS OWN LAYER · trim: MADE AND DELETED IN 1 RUN"}
    - {from: okafor, text: "Deleted, and shipped anyway, to every machine that pulled it. Not any more."}
  complete:
    - {from: okafor, text: "An image never forgets a layer. Clean up in the step that made the mess, or not at all."}
---

## How big an image is

**`docker images` shows each image's size.** From Docker 29 it prints two columns:

| Column | What it is |
|---|---|
| `CONTENT SIZE` | **the layers compressed, as a registry sends them: what a pull downloads** |
| `DISK USAGE` | the space the image takes on this machine |

What's in them depends on how your Docker stores images. A recent Docker Desktop, or Docker Engine
installed fresh at 29 or later, uses the **containerd image store**: it keeps the compressed layers
*and* their unpacked copy, so `DISK USAGE` counts both, and a layer you add shows up there about twice.
An older install keeps only the unpacked copy, so `DISK USAGE` is the image unpacked, and `CONTENT
SIZE` says `0B` for an image built on your machine, since it has never been compressed. A Docker older
than 29 prints a single `SIZE` column, the image unpacked.

**containerd is the part of Docker that stores images and runs containers** (`docker version` names it,
Unit 2.2 module 01). **To see which store you have, run `docker info` and look under `Storage Driver`:
`driver-type: io.containerd.snapshotter.v1` is the containerd store; `overlay2` with no such line is the
older one.** In this module's lab, a 60 MB layer taken out makes the image about 120 MB smaller in
`DISK USAGE` on the containerd store, and about 60 MB smaller on the older one.

**`--format "{{.Tag}} {{.Size}}"` prints the tag and the disk figure**, one image a line. The figures
differ by machine, architecture and store, so **compare images with the same column, on the same
machine**.

## Where the bytes are

**`docker history` (Unit 2.2, module 08) has a `SIZE` column: what each layer added.** **`--format
"{{.Size}} {{.CreatedBy}}"` prints each layer's size and the instruction that made it**, newest first,
and `--no-trunc` prints the instruction in full. **With `--no-trunc`, the base image's own layers print
their whole build scripts, some lines hundreds of characters long: that's normal.** Read the size at
the start of each line, and find your own instructions at the top. **A `RUN` layer shows as `RUN /bin/sh
-c` and the command**, since `RUN` hands its line to the shell (Unit 2.2, module 07), and BuildKit adds
`# buildkit` at the end; the older builder leaves out the `RUN ` and the `# buildkit`. For a small app, almost all of it is the base image's
own layers, at the bottom: Debian and Python are over 150 MB unpacked, the script a few kilobytes.
**`CMD` and `ENV` layers are `0B`: they only record a setting.**

## Deleted isn't gone

**Layers only add. A file deleted by a later instruction is hidden from containers, but every byte of
it stays in the layer that made it, and every pull downloads that layer.** Docker marks the file as
deleted in the new layer, and the old layer is never changed: that's what lets images share layers.
So `RUN rm big.bin` saves nothing, and `docker history` still shows the layer that made `big.bin` at
full size. (The build cache from Unit 2.2 module 08 is different: it stays on the machine that builds,
and isn't part of the image.)

**The fix: make it, use it and delete it in one `RUN`, joining the commands with `&&`**, as in Unit
1.2: each runs only if the one before it worked. The file then never reaches a layer at all. A long
`RUN` can go over several lines, each ending in `\` (in a Dockerfile as in Bash).

The same goes for what a package manager leaves behind. On a Debian-based image:

```dockerfile
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*
```

| Part | What it saves |
|---|---|
| `apt-get update` in the same `RUN` | never installing from stale package lists a cached layer kept |
| **`--no-install-recommends`** | **the packages a package only recommends**, which apt otherwise installs too |
| `rm -rf /var/lib/apt/lists/*` | the package lists `update` downloaded, which nothing needs once installed |
| `pip install --no-cache-dir` | pip's copy of each download (Unit 2.2, module 08) |

## Choosing a base image

**The base image is the biggest single size choice.** The Python images in December 2026, compressed, for
`linux/amd64` and `linux/arm64`:

| Image | Compressed | What it is |
|---|---|---|
| `python:3.14.10` | about 420 MB | Debian with compilers, headers and `git`: for building, not shipping |
| **`python:3.14.10-slim`** | **about 44 MB** | **Debian with just enough to run Python** |
| `python:3.14.10-alpine` | about 18 MB | Alpine Linux |

Most programs, Python included, are built on a **C library**: shared code every program on the system
uses for basic work such as opening files. **Alpine's C library is musl, where Debian's is glibc**, and
a program built for one won't run on the other. **`ldd` lists the shared libraries a program needs, and
`ldd --version` names the C library itself.** Some Python packages contain **compiled code**: parts
written in C and turned into machine code for one kind of system. **A wheel is a package ready to
install, with that code already built.** Most are built for glibc; on musl, pip often has none and **compiles the package from source,
which needs a compiler in the image**: the build slows, and the image grows back. So **`-slim` is the
usual base for Python**, and Alpine pays off for small tools that install nothing compiled.

**On the real station:** this course's `Dockerfile` starts from `python:3.14.10-slim` and installs
with `pip install --no-cache-dir`. It needs nothing from `apt-get`, so it has no lists to clean up.

## Try it

```bash
printf 'FROM alpine:3.24\nRUN head -c 20000000 /dev/urandom > /big.bin\nRUN rm /big.bin\n' | docker build -q -t try-bytes -
docker history try-bytes --format "{{.Size}} {{.CreatedBy}}"
docker images try-bytes
docker pull python:3.14.10-alpine
docker run --rm python:3.14.10-alpine ldd --version
docker run --rm python:3.14.10-slim ldd --version
printf 'FROM python:3.14.10-slim\nRUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*\n' | docker build -q -t try-apt -
docker history try-apt --format "{{.Size}} {{.CreatedBy}}"
docker rmi try-bytes try-apt python:3.14.10-alpine
```

`docker build … -` reads the `Dockerfile` from the pipe, with no folder to send, and `-q` prints only
the new image's ID. The history shows the `head` layer at `20MB` and the `rm` layer at a few kilobytes on
top of it: deleted, and shipped. `docker images try-bytes` counts that 20 MB in both columns, though no
container can see the file. In
the Alpine image, `ldd --version` names `musl libc`, then exits with an error code, which is what musl's
`ldd` does; in the slim image it names `Debian GLIBC`. The `try-apt` history has one `RUN` layer for
the install, about 15 MB for `curl` and what it needs, with no package lists in it.
