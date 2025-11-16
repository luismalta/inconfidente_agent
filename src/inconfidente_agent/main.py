import os
import logging

from inconfidente_agent.agents import FewShotCoTAgent as Agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

os.environ["LANGSMITH_TRACING"] = "true"
os.environ["LANGSMITH_ENDPOINT"] = "https://api.smith.langchain.com"
os.environ["LANGSMITH_API_KEY"] = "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"
os.environ["LANGSMITH_PROJECT"] = "pr-somber-buffalo-6"


question = "Quais são os 10 municípios com maior número de despesas registradas?"

agent = Agent()
# agent.generate_graph_image("graph.png")
print(agent.run_workflow(question))
