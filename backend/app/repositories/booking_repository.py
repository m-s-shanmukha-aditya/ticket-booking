from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Booking


class BookingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, booking: Booking) -> Booking:
        self._session.add(booking)
        self._session.flush()
        return booking

    def get(self, booking_id: int, *, refresh: bool = False) -> Booking | None:
        statement = select(Booking).where(Booking.id == booking_id)
        if refresh:
            statement = statement.execution_options(populate_existing=True)
        return self._session.scalar(statement)

    def for_user(self, user_id: int) -> list[Booking]:
        statement = (
            select(Booking)
            .options(joinedload(Booking.event))
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
        )
        return list(self._session.scalars(statement))