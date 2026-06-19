from typing import Literal

from langchain_core.prompts import PromptTemplate

from config.config import config
from llms.llm_factory import llm
from models.state import State
from models.verification_result import VerificationResult
from core.logger import logger


def routing_tool(state: State) -> Literal["retriever", "general_llm", "web_search"]:
    route = state.get("route")
    logger.info(f"[routing_tool] route={route}")

    if route == "index":
        return "retriever"
    if route == "general":
        return "general_llm"
    return "web_search"


def doc_tool(state: State) -> Literal["rewrite", "generate"]:
    score = state.get("binary_score")
    logger.info(f"[doc_tool] binary_score={score}")
    return "generate" if score == "yes" else "rewrite"


def verify_answer(state: State) -> Literal["__end__", "generate"]:
    if state.get("route") == "general":
        return "__end__"

    question = state.get("latest_query", "")
    context = state["messages"][-1].content
    final_answer = state["messages"][-1].content

    verify_prompt = PromptTemplate(
        template=config.prompt("verify_prompt"),
        input_variables=["question", "context", "final_answer"],
    )
    llm_with_verification = llm.with_structured_output(VerificationResult)
    chain = verify_prompt | llm_with_verification

    result = chain.invoke({
        "question": question,
        "context": context,
        "final_answer": final_answer,
    })

    if result.faithful:
        logger.info("[verify_answer] Faithful")
        return "__end__"

    logger.warning(f"[verify_answer] Not faithful — regenerating. Reason: {result.explanation}")
    return "generate"