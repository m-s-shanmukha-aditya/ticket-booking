from datetime import datetime
from decimal import Decimal

from pydantic import Field, StrictInt

from app.domain.enums import BookingStatus
from app.schemas.common import ORMModel


class CreateBookingRequest(ORMModel):
    tickets: StrictInt = Field(ge=1)


class AddSeatsRequest(ORMModel):
    seats: StrictInt = Field(ge=1)


class BookingResponse(ORMModel):
    id: int
    event_id: int
    user_id: int
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: BookingStatus


class EventSummaryResponse(ORMModel):
    id: int
    code: str
    name: str
    venue: str
    starts_at: datetime


class MyBookingResponse(BookingResponse):
    event: EventSummaryResponse