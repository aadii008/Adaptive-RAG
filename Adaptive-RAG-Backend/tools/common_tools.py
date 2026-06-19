from llms.llm_factory import llm
from core.logger import logger


def enhance_description_with_llm(user_description: str) -> str:

    if not user_description or not user_description.strip():
        return "the user's uploaded documents."

    prompt = f"""
    Rewrite the following user-provided document description to be used as a retriever tool instruction.
    It should clearly state that the tool is only for answering questions about the uploaded content.

    Description: "{user_description}"

    Tool Instruction:"""

    try:
        response = llm.invoke(prompt)
        content = response.content

        if isinstance(content, list):
            content = "".join(
                part if isinstance(part, str) else part.get("text", "")
                for part in content
            )

        enhanced = content.strip()
        logger.info(
            f"Enhanced description: '{user_description}' → ({len(enhanced)} chars)"
        )
        return enhanced
    except Exception as e:
        logger.warning(f"LLM enhancement failed: {e}. Using raw description.")
        return user_description
  

def extract_text(response) -> str:
    content = response.content
    if isinstance(content, list):
        return "".join(
            part if isinstance(part, str) else part.get("text", "")
            for part in content
        ).strip()
    return content.strip()  