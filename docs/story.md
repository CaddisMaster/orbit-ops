# The Life Support mystery: why the station went dark

The thread that runs through the Life Support deck (Units 1.1–1.5, #84). Each unit's comms
carry it forward, and the deck's last module reveals it. Write a unit's clue into its content
when the unit is written. This file is the plan; the content is the record.

**The rule:** every clue is something the learner **finds with that unit's own tools**: a
command they've just been taught, run against files the console task (or the lab's setup)
provides. Never a crew member simply saying it. The crew react to what was found; they don't
find it for you.

## What happened (the answer, kept from the learner until 1.5)

On **2026-09-30** a routine update from the supply depot's package mirror came aboard. It
installed two things nobody asked for:

1. **`/etc/cron.d/scrubber-maint`**: a root cron job that runs `/usr/local/sbin/scrubber-flush`
   at **02:35 every night**, with its output thrown away (`>/dev/null 2>&1`).
2. A new **credential list for the maintenance drone MD-3**, which is why the drone spent that
   night failing to log in at the docking port. It was noise, and it hid the job's own traffic.

`scrubber-flush` sends the scrubber controller's state to an address that **isn't Mission
Control** and waits for a reply. Most nights the reply is empty. On the night of **2026-10-08**
the reply was `FLUSH`, and at **02:40** the job stopped `scrubberd` mid-cycle. Scrubber B went
offline, the backup didn't take over, and half the station went dark.

Who sent `FLUSH`, and how a poisoned update got through the depot, is left open. That's
**Unit 4.5 (DevSecOps: supply chain)**: signed packages, provenance, pinning. The answer to
"how did it get aboard" is the lesson there.

## The clues, unit by unit

| Unit | Module | The clue | What finds it | Status |
|---|---|---|---|---|
| 1.1 Linux | 01 The filesystem tree | Scrubber B went offline at **02:40** on the night of the outage | `ls`, `cd`, `cat /var/log/life-support/scrubbers.log` | written |
| 1.1 Linux | 08 Text tools: grep, sort, uniq, cut, sed, awk | The maintenance drone MD-3 (`10.4.2.17`) hammered the login from 02:11 to 02:34 with "the wrong password list". Someone gave it that list | `awk '{print $1}' … \| sort \| uniq -c \| sort -rn` | written |
| 1.2 Bash | 10 Scheduling with cron | A root job nobody on the crew wrote, **`/etc/cron.d/scrubber-maint`**, runs at **02:35**, five minutes before the outage, and throws its output away. Its script is root-only | `ls /etc/cron.d`, `cat`, `grep … /etc/cron.d/*` | written (#84) |
| 1.3 Git | 03 Reading history | In `~/meridian/station-config`, the commit that added `scrubber-maint` (`b26750b`) is by **`depot-sync`**, dated 2026-09-30, with the message "Update drone credential list". The message doesn't match the diff, which adds the cron job *and* the drone's new list | `git log -S scrubber-flush --oneline` (`-S` searches contents, so it's the command the job runs, not the file's name), `git show HASH` | written (#160) |
| 1.4 Networking | 10 Following a connection | `scrubber-flush`, still running as root since 02:35, holds a connection to **`203.0.113.47:443`**, whose PTR record is **`relay.depot-sync.net`** (and the name points back). Mission Control's `mission.meridian` is `10.4.1.40`. Asked for `/`, the relay says `Server: depot-relay` and "awaiting controller state from meridian/scrubber-b". The crew leave the job running: it's evidence | `sudo ss -tnp` (`ss -tnp` alone doesn't name root's process), `dig -x ADDR +short`, `dig NAME +short`, `curl -v https://relay.depot-sync.net/` | written (#176) |
| 1.5 systemd | 06 The journal | The journal for 02:30–02:45 on 2026-10-08 (the previous boot: the console booted at 08:00): `CRON[5120]` starts `scrubber-flush` at 02:35:01, it logs `sending controller state to 203.0.113.47`, then `reply: FLUSH` at 02:39:58 and `stopping scrubberd.service`, and systemd logs `Stopping scrubberd.service` at 02:40:00. **The reveal**: the crew save the window as evidence, move `scrubber-maint` out of `/etc/cron.d` (kept, not deleted), restart the controller, and Mission Control names the address as not theirs and opens an inquiry into the depot's update feed. Okafor stopped `scrubberd` again at 08:06 (`sudo` in this boot's journal) until he knew | `sudo journalctl --since "2026-10-08 02:30" --until "2026-10-08 02:45" > FILE`, `-u`, `-b -1 -p warning`, `sudo mv` | written (#310) |

## How the crew carry it

- **Okafor** (he/him, decided 2026-10-17, #207) suspects early and says little. He keeps evidence rather than deleting it ("If
  it's what I think it is, it's evidence").
- **MERIDIAN** reports facts in readouts (`/ETC/CRON.D/SCRUBBER-MAINT · 02:35 · ROOT ·
  AUTHOR: NONE ON RECORD`) and never speculates.
- **Mission Control** asked for "everything from the outage" on day 2 and is running "the
  analysis" (1.1 module 02). In 1.5 they name the outside address as not theirs.
- Foreshadowing in units that are already written stays to a line or two of comms, and never
  changes a task.

## Dates and times that must agree

- Outage night: **2026-10-08**. The console's station clock starts that morning at 09:00
  (`STATION_NOW`, gotchas.md).
- Drone logins: 02:11–02:34. Job: **02:35**. Scrubber B offline: **02:40**.
- The update came aboard: **2026-09-30**.
- Addresses: the drone is `10.4.2.17`. Outside addresses use the documentation range
  `203.0.113.0/24` (RFC 5737), never a real one.

# Cargo & Fabrication: the manifest discrepancies

The thread for Unit 2.1 (#395), planned on 2026-11-05 and written in modules 05, 07 and 12, Unit
2.2 (#446), planned on 2026-11-17 for modules 02 and 10, Unit 2.3 (#502), planned on 2026-12-08
for module 03, and Unit 2.4 (#528), planned on 2026-12-28 for module 05. The Life Support rule holds: the learner finds
each clue with the unit's own tools, and the crew only react.

## What happened (kept open past this unit)

The depot shipment of **2026-09-30**, the day the poisoned update came aboard, also delivered **a
crate its manifest doesn't list**. The bay logged it, nobody asked why, and it has sat in the hold
since. Okafor keeps it sealed: "If it's what I think it is, it's evidence."

Unit 2.1 shows that the depot's records and what arrived disagree, and only for that shipment.
Unit 2.2 shows the same day touched the fabrication bay's software: the fabricator image the bay
runs as `meridian/fabricator:stable` was **replaced on 2026-09-30**, under the same tag, by an image
whose author is **`depot-sync`**, the account that consigned C-323 and committed `scrubber-maint`.
Unit 2.3 shows the replacement also dropped the bay's own user: the 09-28 build runs as **`fab`**, and
`stable`, with its `sync-agent`, runs as **root**.
Unit 2.4 shows the same day gave it a way out: an override file nobody mentioned puts the fabricator on
a second network, **`uplink`**. None of these units says what's in the crate or the image, who sent `FLUSH`, or how the update got through.
Those stay open for **Unit 4.5 (DevSecOps: supply chain)**, where pinning by digest is the answer.

**How Unit 2.2's clues reach a learner's own Docker.** A real registry can't hold the bay's images,
so module 02's lab setup builds them locally from fixed Dockerfiles (on `alpine`, by tag): the bay's
known-good build tagged `meridian/fabricator:2026-09-28` (which adds a user `fab` and runs as it,
since #502), and the replacement tagged `meridian/fabricator:stable` (no `USER`, so root). The bay's runbook says `stable` *is* the 09-28 build. Checks never read
the IDs or digests, which differ per machine; they read the labels and what the learner concludes.
Module 10's setup rebuilds the same two images if they're gone, so the capstone doesn't depend on 02's
leftovers. Unit 2.3 module 03's setup always rebuilds both from the same files, so a learner whose 09-28
image predates #502 gets the one with `fab`. `tests/test_docker.py` holds every copy equal.

**How Unit 2.4's clue stays unspoiled.** Module 05's setup unpacks `compose.yaml` and the override from one
base64-encoded archive, so the page says neither what the second file adds (`uplink`) nor who signed it. The lesson does teach the
name `compose.override.yaml`. The bay's `floor` network is
`internal: true`, which is what makes `uplink`, an ordinary network, a way out. The bay runs the 09-28
fabricator there, not `stable`, which Mission Control keeps out of service. `tests/test_compose_unit.py`
holds the archive to this.

## The clues

| Unit | Module | The clue | What finds it | Status |
|---|---|---|---|---|
| 2.1 Python | 05 Files and paths | The 2026-09-30 receiving file has a crate no other record mentions | `pathlib`'s `glob`, reading each file in a loop, `not in` against `stores.txt`: crate **C-323** (deck C, 61.0 kg). The crew react in `challenge_done` (#422) | written (#402) |
| 2.1 Python | 07 JSON and CSV | Comparing the depot's manifest (JSON) with what the bay received (CSV), only the 2026-09-30 shipment disagrees | `json`, `csv.DictReader`, comparing sets by key: run 33's manifest lists C-321, C-322 and C-324, and the bay received C-323 as well. The crew react in `challenge_done` | written (#404) |
| 2.1 Python | 12 Capstone: retries and logging | The hold scanner's record for C-323 says it was **consigned by `depot-sync`**, while run 33's other crates say `depot stores`: the crate came in on the depot's feed, not off its shelves. The records go to Mission Control's inquiry, and C-323 stays sealed | The learner's own CLI, `scan_crate.py`: `argparse`, `requests` with retries and backoff, `logging`. The crew react in `lab_done` (#422) | written (#409) |
| 2.2 Docker | 02 Images, tags and digests | The bay's runbook says `meridian/fabricator:stable` is the 2026-09-28 build, but `docker images` shows `stable` and `2026-09-28` as two different images, and `stable`'s `org.opencontainers.image.created` label says **2026-09-30**: the tag was moved to a new image that day. The crew react in `lab_done` | `docker images meridian/fabricator` (two IMAGE IDs for what should be one), `docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.created"}}'` on each tag | written (#448) |
| 2.2 Docker | 10 Capstone: ship the scanner | The replacement `stable` image's `org.opencontainers.image.authors` label is **`depot-sync`** (the 09-28 build's is `fabrication bay`), and `docker history --no-trunc` on `stable` shows a layer adding `/usr/local/bin/sync-agent`, which the 09-28 build's Dockerfile doesn't have. What it does stays sealed. The records go to Mission Control's inquiry with C-323's. The crew react in `lab_done` | `docker image inspect --format` on the labels, `docker history --no-trunc` on `stable` | written (#456) |
| 2.3 Dockerfile hardening | 03 Not as root | Checking who the bay's images run as: the 2026-09-28 build's user is **`fab`**, and `stable` has none, so it runs as **root**, `sync-agent` and all. What `sync-agent` does stays sealed. The crew react in `lab_done` | `docker image inspect --format '{{.Config.User}}'` on each tag, and `docker run --rm IMAGE id` to show `uid=1000(fab)` against `uid=0(root)` | written (#505) |
| 2.4 Compose | 05 More than one file | The bay's `compose.yaml` keeps the fabricator on the bay's own network, but the project that runs has it on a second one, **`uplink`**. It comes from a `compose.override.yaml` nobody mentioned, labelled **2026-09-30** and **`depot-sync`**, which Compose loads without being asked. What `sync-agent` sends, and where, stays sealed: no address is named. The crew react in `lab_done` | `docker compose config` against `docker compose -f compose.yaml config`, then reading the second file | written (#528) |

The modules between them stay ordinary fabrication-bay jobs, with a line or two of comms at most.
Use only the dates and names in the Life Support section above, and put any new outside address in
`203.0.113.0/24`.
