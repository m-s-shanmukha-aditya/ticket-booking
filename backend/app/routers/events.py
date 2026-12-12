from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Response, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db, require_admin
from app.domain.errors import InvalidInput
from app.domain.enums import Category
from app.models import Event, User
from app.schemas.bookings import AddSeatsRequest, CreateBookingRequest, BookingResponse
from app.schemas.events import EventCreate, EventResponse, EventSearch, EventUpdate
from app.services.booking_service import BookingService
from app.services.event_service import EventService


router = APIRouter(prefix="/api/events", tags=["events"])


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    session: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Event:
    return EventService(session).create(**payload.model_dump())


@router.get("", response_model=list[EventResponse])
def list_events(
    session: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[Event]:
    return EventService(session).list_upcoming()


@router.get("/search", response_model=list[EventResponse])
def search_events(
    name: str | None = None,
    venue: str | None = None,
    category: Category | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    price_min: Decimal | None = Query(default=None, ge=0),
    price_max: Decimal | None = Query(default=None, ge=0),
    session: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[Event]:
    try:
        filters = EventSearch(
            name=name,
            venue=venue,
            category=category,
            date_from=date_from,
            date_to=date_to,
            price_min=price_min,
            price_max=price_max,
        )
    except ValidationError as error:
        raise InvalidInput("invalid event search filters") from error
    return EventService(session).search(**filters.model_dump())


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    payload: EventUpdate,
    session: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Event:
    return EventService(session).update(event_id, **payload.model_dump())


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    session: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Response:
    EventService(session).delete(event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/book", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def book_event(
    event_id: int,
    payload: CreateBookingRequest,
    session: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return BookingService(session).book(
        user_id=user.id,
        event_id=event_id,
        tickets=payload.tickets,
    )


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    payload: AddSeatsRequest,
    session: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> Event:
    return EventService(session).add_seats(event_id, payload.seats)