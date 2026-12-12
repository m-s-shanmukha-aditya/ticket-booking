from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.domain.errors import (
    AdminRequired,
    BookingAlreadyCancelled,
    BookingNotFound,
    DomainError,
    DuplicateEventCode,
    EmailAlreadyRegistered,
    EventAlreadyStarted,
    EventHasBookings,
    EventNotFound,
    InsufficientSeats,
    InvalidCredentials,
    InvalidInput,
    InvalidSeatCount,
    InvalidTicketCount,
    InvalidToken,
    NotBookingOwner,
)


_STATUS_BY_ERROR = {
    AdminRequired: 403,
    NotBookingOwner: 403,
    BookingNotFound: 404,
    EventNotFound: 404,
    InvalidCredentials: 401,
    InvalidToken: 401,
    BookingAlreadyCancelled: 409,
    DuplicateEventCode: 409,
    EmailAlreadyRegistered: 409,
    EventAlreadyStarted: 409,
    EventHasBookings: 409,
    InsufficientSeats: 409,
    InvalidInput: 422,
    InvalidSeatCount: 422,
    InvalidTicketCount: 422,
}


async def domain_error_handler(request: Request, error: DomainError) -> JSONResponse:
    status_code = _STATUS_BY_ERROR.get(type(error), 422)
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
    return JSONResponse(
        status_code=status_code,
        content={"detail": str(error)},
        headers=headers,
    )


def register_error_handlers(application: FastAPI) -> None:
    application.add_exception_handler(DomainError, domain_error_handler)