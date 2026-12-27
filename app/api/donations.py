from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, BeforeValidator, PlainSerializer, WithJsonSchema

from app.api.shared import ErrorResponse
from app.domain.donations import AmountNotAllowed, UserNotFound
from app.services import donations

router = APIRouter()


def uuid_or_none(value: object) -> UUID | None:
    try:
        return UUID(str(value))
    except ValueError:
        return None


# In answers an amount is text with 2 decimal places, for example "50.00".
Amount = Annotated[Decimal, PlainSerializer(lambda amount: f"{amount:.2f}", return_type=str)]


class DonateRequest(BaseModel):
    # A user ID that is missing or not a UUID becomes None, and the service answers that the
    # user does not exist. A missing amount becomes "", and the amount rule refuses it.
    user_id: Annotated[UUID | None, BeforeValidator(uuid_or_none)] = None
    # Any type gets in here, so that donate() can give its own error. The API docs show text.
    amount: Annotated[Any, WithJsonSchema({"type": "string"})] = ""


class DonateResponse(BaseModel):
    id: UUID
    amount: Amount


class DonationResponse(BaseModel):
    id: UUID
    username: str
    amount: Amount
    created_at: datetime


class PoolResponse(BaseModel):
    amount: Amount


@router.post(
    "/donations",
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def donate(request: DonateRequest) -> DonateResponse:
    if not isinstance(request.amount, str):
        raise HTTPException(422, "an amount must be text")
    try:
        donation = donations.donate(request.user_id, request.amount)
    except UserNotFound as error:
        raise HTTPException(404, str(error)) from error
    except AmountNotAllowed as error:
        raise HTTPException(422, str(error)) from error
    return DonateResponse(id=donation.id, amount=donation.amount)


@router.get("/donations")
def list_donations() -> list[DonationResponse]:
    return [
        DonationResponse(
            id=donation.id,
            username=donation.username,
            amount=donation.amount,
            created_at=donation.created_at.astimezone(UTC),
        )
        for donation in donations.newest_donations()
    ]


@router.get("/pool")
def show_pool() -> PoolResponse:
    return PoolResponse(amount=donations.pool_amount())
