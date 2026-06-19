from rag.retriever_setup import get_retriever
from core.logger import logger


class SimpleAgentExecutor:

    def __init__(self):
        self.retriever_tool = get_retriever()

    def invoke(self, input_dict: dict) -> dict:
      
        query = input_dict.get("input", "")
        logger.info(f"[agent] retrieving for: {query[:80]}")

        result = self.retriever_tool.invoke({"query": query})

        return {
            "output": result if isinstance(result, str) else str(result),
            "intermediate_steps": [],
        }

agent_executor = SimpleAgentExecutor()
logger.info("Simple retriever-based agent initialized")