from typing import Literal
from pydantic import BaseModel, Field


class RouteIdentifier(BaseModel):

    route: Literal["index", "general", "search"] = Field(
        ...,
        description=(
            "Where to route the question:\n"
            "  'index'   — answerable from indexed/uploaded documents\n"
            "  'general' — answerable from general knowledge\n"
            "  'search'  — requires real-time / web information"
        ),
    )