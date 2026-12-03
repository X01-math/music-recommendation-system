from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=64)
    nickname: str | None = Field(default=None, max_length=50)


class LoginIn(BaseModel):
    username: str
    password: str


class ProfileUpdateIn(BaseModel):
    nickname: str | None = Field(default=None, max_length=50)
    interest_tags: list[str] | None = None


class UserOut(BaseModel):
    id: int
    username: str
    nickname: str | None
    role: str
    interest_tags: list[str] = []


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
