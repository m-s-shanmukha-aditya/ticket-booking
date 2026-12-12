from datetime import datetime
from decimal import Decimal

from pydantic import Field, StrictInt, field_validator, model_validator

from app.domain.enums import Category
from app.schemas.common import ORMModel, TimezoneAwareModel


class EventFields(TimezoneAwareModel):
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=255)
    venue: str = Field(min_length=1, max_length=255)
    category: Category
    starts_at: datetime
    price: Decimal = Field(ge=0, decimal_places=2)


class EventCreate(EventFields):
    seats_available: StrictInt = Field(ge=0)


class EventUpdate(EventFields):
    pass


class EventResponse(ORMModel):
    id: int
    code: str
    name: str
    venue: str
    category: Category
    starts_at: datetime
    price: Decimal
    seats_available: int


class EventSearch(TimezoneAwareModel):
    name: str | None = None
    venue: str | None = None
    category: Category | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    price_min: Decimal | None = Field(default=None, ge=0)
    price_max: Decimal | None = Field(default=None, ge=0)

    @field_validator("date_from", "date_to")
    @classmethod
    def require_date_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("datetime must include a timezone")
        return value

    @model_validator(mode="after")
    def validate_ranges(self):
        if self.price_min is not None and self.price_max is not None:
            if self.price_min > self.price_max:
                raise ValueError("price_min must not exceed price_max")
        if self.date_from is not None and self.date_to is not None:
            if self.date_from > self.date_to:
                raise ValueError("date_from must not be after date_to")
        return self