"""联系表单请求/响应模型。"""
from pydantic import BaseModel, Field


class ContactRequest(BaseModel):
    name: str = Field(default="", max_length=100, description="发送者称呼")
    email: str = Field(..., max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", description="发送者邮箱")
    message: str = Field(..., min_length=1, max_length=3000, description="留言内容")


class ContactResponse(BaseModel):
    success: bool
    message: str
