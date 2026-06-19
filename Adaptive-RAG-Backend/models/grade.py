from typing import Literal
from pydantic import BaseModel, Field


class Grade(BaseModel):
    binary_score: Literal["yes", "no"] = Field(
        ...,
        description="'yes' if the retrieved context is relevant to the question, else 'no'.",
    )