import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class BookIn(BaseModel):
    isbn: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=200)
    author: str = Field(min_length=1, max_length=100)
    copies: int = Field(ge=1, le=100)


class BookOut(BookIn):
    id: int
    available: int


class MemberIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=120)


class MemberOut(MemberIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class IssueIn(BaseModel):
    book_id: int
    member_id: int
    issued_on: dt.date = Field(default_factory=dt.date.today)


class LoanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    book_id: int
    member_id: int
    issued_on: dt.date
    due_on: dt.date
    returned_on: dt.date | None
    fine: int
