from langchain_community.tools import TavilySearchResults
from langchain_core.messages import AIMessage
from langchain_core.prompts import PromptTemplate
from langgraph.constants import START, END
from langgraph.graph.state import StateGraph

from config.config import config
from config.settings import settings
from llms.llm_factory import llm
from models.grade import Grade
from models.route_identifier import RouteIdentifier
from models.state import State
from rag.reAct_agent import agent_executor
from rag.retriever_setup import _get_vectorstore
from tools.graph_tools import routing_tool, doc_tool
from core.logger import logger

def query_classifier(state: State):
    """Classify whether the query is for index / general / web search."""
    question = state["messages"][-1].content

    vectorstore = _get_vectorstore()
    docs = vectorstore.as_retriever(
        search_kwargs={"k": settings.TOP_K}
    ).invoke(question)
    context = "\n\n".join(d.page_content for d in docs) if docs else "No context."

    logger.info(f"[query_classifier] question='{question[:80]}' | ctx_chunks={len(docs)}")

    llm_with_route = llm.with_structured_output(RouteIdentifier)
    classify_prompt = PromptTemplate(
        template=config.prompt("classify_prompt"),
        input_variables=["question", "context"],
    )
    chain = classify_prompt | llm_with_route
    result = chain.invoke({"question": question, "context": context})

    logger.info(f"[query_classifier] route={result.route}")
    return {
        "messages": state["messages"],
        "route": result.route,
        "latest_query": question,
    }


def general_llm(state: State):
    """Answer using general world knowledge (no retrieval)."""
    logger.info("[general_llm] answering from general knowledge")
    result = llm.invoke(state["messages"])
    return {"messages": result}


def retriever_node(state: State):
    """Retrieve from indexed docs via the ReAct agent."""
    query = state["latest_query"]
    logger.info(f"[retriever_node] query='{query[:80]}'")

    result = agent_executor.invoke({"input": query})

    intermediate_steps = result.get("intermediate_steps", [])
    tool_calls = [
        {"tool": action.tool, "input": action.tool_input}
        for action, _ in intermediate_steps
    ]

    new_message = AIMessage(
        content=result["output"],
        additional_kwargs={"tool_calls": tool_calls},
    )
    return {"messages": [new_message]}


def grade(state: State):
    """Grade retrieved context against the question."""
    context = state["messages"][-1].content
    question = state["latest_query"]

    grading_prompt = PromptTemplate(
        template=config.prompt("grading_prompt"),
        input_variables=["question", "context"],
    )
    llm_with_grade = llm.with_structured_output(Grade)
    chain = grading_prompt | llm_with_grade

    result = chain.invoke({"question": question, "context": context})
    logger.info(f"[grade] binary_score={result.binary_score}")
    return {
        "messages": state["messages"],
        "binary_score": result.binary_score,
    }


def rewrite_query(state: State):
    """Rewrite the query for better retrieval."""
    query = state["latest_query"]
    rewrite_prompt = PromptTemplate(
        template=config.prompt("rewrite_prompt"),
        input_variables=["query"],
    )
    chain = rewrite_prompt | llm
    result = chain.invoke({"query": query})

    new_query = (
        result.content if isinstance(result.content, str)
        else " ".join(
            part if isinstance(part, str) else part.get("text", "")
            for part in result.content
        )
    ).strip()

    logger.info(f"[rewrite_query] new='{new_query[:80]}'")
    return {"latest_query": new_query}


def generate(state: State):
    """Generate the final user-facing answer."""
    context = state["messages"][-1].content
    generate_prompt = PromptTemplate(
        template=config.prompt("generate_prompt"),
        input_variables=["context"],
    )
    chain = generate_prompt | llm
    result = chain.invoke({"context": context})

    answer = (
        result.content if isinstance(result.content, str)
        else " ".join(
            part if isinstance(part, str) else part.get("text", "")
            for part in result.content
        )
    ).strip()
    logger.info(f"[generate] answer_len={len(answer)}")
    return {"messages": [AIMessage(content=answer)]}


def web_search(state: State):
    """Fall back to Tavily web search for fresh / external info."""
    logger.info("[web_search] running Tavily")
    search_tool = TavilySearchResults()
    results = search_tool.invoke(state["latest_query"])

    contents = [r["content"] for r in results if "content" in r]
    joined = "\n\n".join(contents) if contents else "No web results found."

    return {"messages": [AIMessage(content=joined)]}

graph = StateGraph(State)

graph.add_node("query_analysis", query_classifier)
graph.add_node("retriever", retriever_node)
graph.add_node("grade", grade)
graph.add_node("generate", generate)
graph.add_node("rewrite", rewrite_query)
graph.add_node("web_search", web_search)
graph.add_node("general_llm", general_llm)


graph.add_edge(START, "query_analysis")

graph.add_conditional_edges("query_analysis", routing_tool)

graph.add_edge("retriever", "grade")
graph.add_conditional_edges("grade", doc_tool)
graph.add_edge("rewrite", "retriever")

graph.add_edge("web_search", "generate")
graph.add_edge("generate", END)
graph.add_edge("general_llm", END)

builder = graph.compile()

logger.info("Adaptive RAG graph compiled")