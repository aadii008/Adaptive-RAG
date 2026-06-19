from pydantic import BaseModel, Field

class VerificationResult(BaseModel):

    faithful: bool = Field(
        ...,
        description="True if every part of the answer is supported by the context.",
    )
    explanation: str = Field(
        default="",
        description="Short explanation of the verification decision.",
    )