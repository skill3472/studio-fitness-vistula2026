from collections.abc import Generator
from contextlib import contextmanager

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)

from auth.dependencies import get_admin, get_optional_user, get_user
from auth.models import User
from common import mail
from common.db.dependencies import get_db
from passes.exceptions import PassException
from schedule.exceptions import ScheduleException
from schedule.models import (
    BookingRead,
    CancelledReservationRead,
    ClassTypeRead,
    ParticipantList,
    ParticipantRead,
    ReservationCancel,
    ReservationRead,
    RoomRead,
    SessionCreate,
    SessionRead,
    SessionUpdate,
    TrainerGrant,
    TrainerRead,
)
from schedule.service import ScheduleService, reservation_read, session_read

router = APIRouter()
reservations_router = APIRouter()


@contextmanager
def domain_errors() -> Generator[None]:
    """
    Turns domain errors into HTTP errors with the message from the user story.
    """
    try:
        yield
    except (ScheduleException, PassException) as e:
        raise HTTPException(status_code=e.status_code, detail=str(e)) from None


# --- Dictionaries ---------------------------------------------------------------


@router.get("/class-types")
def list_class_types(db=Depends(get_db)) -> list[ClassTypeRead]:
    """Class types, for the filter and the admin's form. Public."""
    return [
        ClassTypeRead.model_validate(t) for t in ScheduleService(db).list_class_types()
    ]


@router.get("/trainers")
def list_trainers(db=Depends(get_db)) -> list[TrainerRead]:
    """Trainers, for the filter and the admin's form. Public."""
    return [TrainerRead.model_validate(t) for t in ScheduleService(db).list_trainers()]


@router.post("/trainers", status_code=status.HTTP_201_CREATED)
def grant_trainer(
    data: TrainerGrant, db=Depends(get_db), admin: User = Depends(get_admin)
) -> TrainerRead:
    """
    Gives a client the trainer role (US-02-08). Admin only. The account stops
    being a client: it cannot book until the role is taken back (sfv-4).
    """
    with domain_errors():
        return TrainerRead.model_validate(
            ScheduleService(db).grant_trainer(data.user_id)
        )


@router.delete("/trainers/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_trainer(
    user_id: int, db=Depends(get_db), admin: User = Depends(get_admin)
) -> Response:
    """
    Takes the trainer role back; the account becomes a client (US-02-08). Refused
    while the trainer has classes that are not over. Admin only.
    """
    with domain_errors():
        ScheduleService(db).revoke_trainer(user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/rooms")
def list_rooms(db=Depends(get_db)) -> list[RoomRead]:
    """Rooms, for the admin's form. Public."""
    return [RoomRead.model_validate(r) for r in ScheduleService(db).list_rooms()]


# --- Schedule (US-02-01) --------------------------------------------------------


@router.get("/sessions")
def list_sessions(
    class_type_id: int | None = Query(default=None),
    trainer_id: int | None = Query(default=None),
    db=Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> list[SessionRead]:
    """
    Classes from now for 14 days (today included), by start time (US-02-01).
    Public; with a token, `booked_by_me` tells which ones the user booked.
    A personal training is listed only for its client, its trainer and admins.
    """
    return ScheduleService(db).list_schedule(user, class_type_id, trainer_id)


@router.get("/sessions/{session_id}")
def get_session(
    session_id: int,
    db=Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> SessionRead:
    with domain_errors():
        return ScheduleService(db).get_session_read(session_id, user)


# --- Managing the schedule (US-02-05, US-02-06), admin only --------------------


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
def create_session(
    data: SessionCreate, db=Depends(get_db), admin: User = Depends(get_admin)
) -> SessionRead:
    with domain_errors():
        return session_read(ScheduleService(db).create_session(data))


@router.patch("/sessions/{session_id}")
def update_session(
    session_id: int,
    data: SessionUpdate,
    db=Depends(get_db),
    admin: User = Depends(get_admin),
) -> SessionRead:
    with domain_errors():
        return session_read(ScheduleService(db).update_session(session_id, data))


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: int, db=Depends(get_db), admin: User = Depends(get_admin)
) -> Response:
    with domain_errors():
        ScheduleService(db).delete_session(session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/sessions/{session_id}/cancel")
def cancel_session(
    session_id: int,
    background_tasks: BackgroundTasks,
    db=Depends(get_db),
    admin: User = Depends(get_admin),
) -> SessionRead:
    """
    Cancels a class; its reservations become "Odwołana" (US-02-06). The booked
    clients get an e-mail, sent after the response (PO decision sfv-16).
    """
    service = ScheduleService(db)
    with domain_errors():
        session = service.cancel_session(session_id)
    background_tasks.add_task(mail.send, service.class_cancelled_mails(session))
    return session_read(session)


# --- Booking (US-02-02) and participants (US-02-07) -----------------------------


@router.post("/sessions/{session_id}/reservations", status_code=status.HTTP_201_CREATED)
def book_session(
    session_id: int, db=Depends(get_db), user: User = Depends(get_user)
) -> BookingRead:
    """
    Books the class for the logged-in client. `warning` is set when the
    reservation can no longer be cancelled (less than 12 h before the class).
    """
    with domain_errors():
        reservation, warning = ScheduleService(db).book(user, session_id)
    return BookingRead(**reservation_read(reservation).model_dump(), warning=warning)


@router.get("/sessions/{session_id}/participants")
def list_participants(
    session_id: int, db=Depends(get_db), user: User = Depends(get_user)
) -> ParticipantList:
    """Who has an active reservation. The class's trainer or an admin only."""
    with domain_errors():
        session, reservations = ScheduleService(db).list_participants(user, session_id)
    return ParticipantList(
        session=session_read(session),
        participants=[
            ParticipantRead(
                reservation_id=r.id,
                user_id=r.user_id,
                first_name=r.user.first_name,
                last_name=r.user.last_name,
            )
            for r in reservations
        ],
    )


# --- Reservations (US-02-03, US-02-04) ------------------------------------------


@reservations_router.get("/me")
def list_my_reservations(
    db=Depends(get_db), user: User = Depends(get_user)
) -> list[ReservationRead]:
    """
    All of the logged-in user's reservations, by class start (US-02-04). An active
    one whose class has ended has status "completed" ("Odbyta").
    """
    return [reservation_read(r) for r in ScheduleService(db).list_reservations(user.id)]


@reservations_router.post("/{reservation_id}/cancel")
def cancel_reservation(
    reservation_id: int,
    data: ReservationCancel | None = None,
    db=Depends(get_db),
    user: User = Depends(get_user),
) -> CancelledReservationRead:
    """
    Cancels a reservation (US-02-03): the client their own, up to 12 h before the
    class; an admin anyone's, until the class starts. When an admin cancels less
    than 12 h before, the entry comes back only with `refund_exception: true`
    (PO decision sfv-15). The body is optional.
    """
    refund_exception = data.refund_exception if data else False
    with domain_errors():
        reservation, returned = ScheduleService(db).cancel_reservation(
            user, reservation_id, refund_exception=refund_exception
        )
    return CancelledReservationRead(
        **reservation_read(reservation).model_dump(), entry_returned=returned
    )
