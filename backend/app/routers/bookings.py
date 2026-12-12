from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_db
from app.models import Booking, User
from app.schemas.bookings import BookingResponse, MyBookingResponse
from app.services.booking_service import BookingService


router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/me", response_model=list[MyBookingResponse])
def my_bookings(
    session: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[Booking]:
    return BookingService(session).for_user(user.id)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    session: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Booking:
    return BookingService(session).cancel(booking_id=booking_id, user_id=user.id)