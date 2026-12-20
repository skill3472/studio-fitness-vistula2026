from fastapi import status


class ScheduleException(BaseException):
    """
    Base schedule exception. Messages are user-facing (Polish), as in the user stories.
    """

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_message: str = ""

    def __init__(self, message: str | None = None):
        super().__init__(message or self.default_message)


# --- Not found / not allowed ----------------------------------------------------


class SessionNotFound(ScheduleException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Nie znaleziono zajęć"


class ReservationNotFound(ScheduleException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Nie znaleziono rezerwacji"


class ClassTypeNotFound(ScheduleException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Nie znaleziono rodzaju zajęć"


class TrainerNotFound(ScheduleException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Nie znaleziono trenera"


class RoomNotFound(ScheduleException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Nie znaleziono sali"


class ClientNotFound(ScheduleException):
    """The client chosen for a personal training does not exist (sfv-19)."""

    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Nie znaleziono klienta"


class Forbidden(ScheduleException):
    """US-02-03 #6, US-02-05 #16, US-02-07 #4 and #6."""

    status_code = status.HTTP_403_FORBIDDEN
    default_message = "Brak uprawnień"


# --- Booking (US-02-02) ---------------------------------------------------------


class BookingRefused(ScheduleException):
    status_code = status.HTTP_409_CONFLICT


class SessionCancelled(BookingRefused):
    """US-02-02 #11, BR-05."""

    default_message = "Zajęcia zostały odwołane"


class BookingClosed(BookingRefused):
    """US-02-02 #10, BR-05."""

    default_message = "Zapisy na te zajęcia są zamknięte"


class AlreadyBooked(BookingRefused):
    """US-02-02 #8, BR-02."""

    default_message = "Masz już rezerwację na te zajęcia"


class OverlappingBooking(BookingRefused):
    """US-02-02 #12, BR-06."""

    default_message = "Masz w tym czasie inne zajęcia"


class NoFreeSpots(BookingRefused):
    """US-02-02 #7 and #14, BR-01."""

    default_message = "Brak wolnych miejsc"


# --- Cancelling a reservation (US-02-03) ----------------------------------------


class CancellationRefused(ScheduleException):
    status_code = status.HTTP_409_CONFLICT


class TooLateToCancel(CancellationRefused):
    """US-02-03 #3, BR-07."""

    default_message = "Za późno na anulowanie"


class ClassAlreadyStarted(CancellationRefused):
    """US-02-03 #4, US-02-06 #4."""

    default_message = "Zajęcia już się rozpoczęły"


class ReservationNotActive(CancellationRefused):
    """US-02-03 #5."""

    default_message = "Rezerwacja nie jest aktywna"


# --- Managing the schedule (US-02-05, US-02-06) ---------------------------------


class InvalidSession(ScheduleException):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT


class PersonalSessionCapacity(InvalidSession):
    """A personal training is for its one assigned client (sfv-19)."""

    default_message = "Trening personalny ma 1 miejsce"


class SessionInPast(InvalidSession):
    """US-02-05 #3."""

    default_message = "Nie można dodać zajęć w przeszłości"


class EndBeforeStart(InvalidSession):
    """US-02-05 #5."""

    default_message = "Koniec zajęć musi być później niż początek"


class ScheduleConflict(ScheduleException):
    status_code = status.HTTP_409_CONFLICT


class TrainerBusy(ScheduleConflict):
    """US-02-05 #6."""

    default_message = "Trener jest zajęty w tym czasie"


class RoomBusy(ScheduleConflict):
    """US-02-05 #7."""

    default_message = "Sala jest zajęta w tym czasie"


class CapacityBelowBooked(ScheduleConflict):
    """US-02-05 #10, BR-09."""

    default_message = "Limit miejsc nie może być mniejszy niż liczba zapisanych osób"


class TimeChangeWithBookings(ScheduleConflict):
    """US-02-05 #12, BR-10."""

    default_message = "Odwołaj zajęcia i dodaj nowy termin"


class ClientChangeWithBookings(ScheduleConflict):
    """A booked personal training cannot be handed to another client (sfv-19)."""

    default_message = "Odwołaj zajęcia i dodaj nowy termin"


class DeleteWithReservations(ScheduleConflict):
    """US-02-05 #15, BR-08."""

    default_message = "Odwołaj zajęcia zamiast usuwać"


class SessionNotEditable(ScheduleConflict):
    """Cancelled classes and classes that have started are no longer changed."""

    default_message = (
        "Nie można edytować zajęć, które się rozpoczęły lub zostały odwołane"
    )


class AlreadyCancelled(ScheduleConflict):
    """US-02-06 #5."""

    default_message = "Zajęcia są już odwołane"


# --- Trainer role (SFV-62) ------------------------------------------------------


class UserNotFound(ScheduleException):
    status_code = status.HTTP_404_NOT_FOUND
    default_message = "Nie znaleziono użytkownika"


class TrainerRoleRefused(ScheduleException):
    status_code = status.HTTP_409_CONFLICT


class AlreadyTrainer(TrainerRoleRefused):
    default_message = "Użytkownik jest już trenerem"


class NotAClient(TrainerRoleRefused):
    """A user has one role at a time (SFV-62, sfv-4): an admin is not made a trainer."""

    default_message = "Uprawnienia trenera można nadać tylko klientowi"


class ClientHasUpcomingClasses(TrainerRoleRefused):
    """
    A trainer cannot book (sfv-4), so a client with upcoming reservations or
    personal trainings keeps the client role until they are over or cancelled.
    """

    default_message = "Klient ma zaplanowane zajęcia"


class TrainerHasUpcomingClasses(TrainerRoleRefused):
    """SFV-62 #2: the role stays while the trainer has classes to run."""

    default_message = "Trener ma zaplanowane zajęcia"
