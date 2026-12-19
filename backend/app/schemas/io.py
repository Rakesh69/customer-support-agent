from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str


class TokenOut(BaseModel):
    token: str
    user: UserOut


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class SourceOut(BaseModel):
    title: str
    kind: str
    excerpt: str


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    body: str
    sources: list[SourceOut] | None = None
    created_at: datetime


class ItemOut(BaseModel):
    name: str
    sku: str
    qty: int
    unit_cents: int
    final_sale: bool


class OrderOut(BaseModel):
    id: int
    number: str
    status: str
    placed_at: datetime
    delivered_at: datetime | None
    total_cents: int
    city: str
    region: str
    tracking: str | None
    customer_name: str
    customer_email: str
    items: list[ItemOut]
    eligibility: str
    eligibility_note: str


class HelpIn(BaseModel):
    token: str | None = None
    name: str | None = Field(default=None, max_length=80)
    email: EmailStr | None = None
    message: str = Field(min_length=1, max_length=2000)


class HelpOut(BaseModel):
    token: str
    status: str
    intent: str | None
    messages: list[MessageOut]


class InboxRow(BaseModel):
    id: int
    status: str
    intent: str | None
    customer_name: str
    customer_email: str
    preview: str
    updated_at: datetime
    assignee_name: str | None


class ConversationOut(BaseModel):
    id: int
    status: str
    intent: str | None
    customer_name: str
    customer_email: str
    assignee_name: str | None
    messages: list[MessageOut]
    orders: list[OrderOut]
    updated_at: datetime


class ReplyIn(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


class SuggestOut(BaseModel):
    text: str
    sources: list[SourceOut]


class ArticleIn(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    body: str = Field(min_length=20, max_length=20_000)
    kind: str
    product: str | None = Field(default=None, max_length=80)
    published: bool = True


class ArticlePatch(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    body: str | None = Field(default=None, min_length=20, max_length=20_000)
    kind: str | None = None
    product: str | None = Field(default=None, max_length=80)
    published: bool | None = None


class ArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    title: str
    body: str
    product: str | None
    published: bool
    updated_at: datetime


class TicketIn(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    body: str = Field(min_length=20, max_length=20_000)
    product: str | None = Field(default=None, max_length=80)


class StatsOut(BaseModel):
    waiting: int
    bot: int
    human: int
    closed: int
    articles: int
    orders: int


class SampleOut(BaseModel):
    articles: int
    orders: int
    conversations: int
    passages: int
