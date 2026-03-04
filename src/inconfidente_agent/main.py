import logging

from inconfidente_agent.agents.din_agent import Din as Agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


question = "Quais são os 10 municípios com maior número de despesas registradas?"

agent = Agent()
# agent.generate_graph_image("graph.png")
print(agent.run_workflow(question))
