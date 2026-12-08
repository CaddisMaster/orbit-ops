"""The console readout in the header of every signed-in page,
"SYSTEMS ONLINE 3/170 · STREAK 5 · CARDS DUE 4 · UPLINK ONLINE", and the comms log
beside it (#38).

A FastAPI dependency, so a page opts in with `console: Readout =
Depends(console_readout)` and passes it to its template. It shares the
request's user, catalog and session (FastAPI caches dependencies per request),
and reads only: the streak is computed without recording freezes, which stays
the dashboard's job.
"""

from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app import comms, progress, spend
from app.content import Catalog, get_catalog
from app.db import get_db
from app.game import srs, streaks
from app.models import User
from app.scenery import Scenery, scenery
from app.security import require_user


@dataclass(frozen=True)
class Readout:
    online: int  # modules complete
    systems: int  # modules in the curriculum
    streak: int
    comms: tuple[comms.Line, ...] = ()  # the comms log beside the page (#38)
    cards_due: int = 0  # flashcards in the review queue (#52)
    uplink: bool = False  # AI features available: a key, and budget left this month (#120)
    scenery: Scenery = Scenery()  # what the room behind the laptop shows (#469)


def console_readout(
    request: Request,
    user: User = Depends(require_user),
    catalog: Catalog = Depends(get_catalog),
    db: Session = Depends(get_db),
) -> Readout:
    completed = progress.completed_slugs(db, user.id)
    today = streaks.today()
    return Readout(
        online=len(completed & catalog.modules.keys()),
        systems=len(catalog.modules),
        streak=streaks.peek(db, user.id, today).length,
        cards_due=len(srs.queue(db, user.id, catalog, completed, today).due),
        uplink=spend.uplink_online(db),
        scenery=scenery(catalog, completed),
        # On a module page, the module being worked on adds its briefing.
        comms=tuple(comms.history(db, user.id, catalog, request.path_params.get("slug"))),
    )
