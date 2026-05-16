import logging
import os
from pathlib import Path

from inconfidente_agent.agents.din_agent import Din as Agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# configure a dedicated file logger that only records logs from this module
repo_root = Path(__file__).resolve().parents[2]
logs_dir = repo_root / "logs"
logs_dir.mkdir(parents=True, exist_ok=True)
log_file = logs_dir / "main.log"
file_handler = logging.FileHandler(str(log_file), encoding="utf-8")
file_handler.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
file_handler.setFormatter(formatter)
if not any(isinstance(h, logging.FileHandler) and getattr(h, 'baseFilename', '') == str(log_file) for h in logger.handlers):
    logger.addHandler(file_handler)
logger.propagate = False


question = "Para cada município em 2025, identifique o trimestre com maior e menor valor de despesa. Mostre os 10 municípios com maior valor no trimestre de pico."

model = "qwen/qwen3-14b"
agent = Agent(provider="anthropic", model=model, temperature=0.7, top_p=0.8)
result = agent.run_workflow(question)
logger.info(f"Result for model {model}: {result}")

# models = [
#     "qwen/qwen3-14b",
#     "qwen/qwen3-coder-30b",

#     "google/gemma-4-31b",
#     "google/gemma-4-26b-a4b",
#     "google/gemma-4-e2b",

#     "gpt-oss:20b",
#     "ministral-3:14b",
#     "zai-org/glm-4.7-flash",
# ]

# for model in models:
#     logger.info(f"Running agent with model: {model}")
#     agent = Agent(provider="openai", model=model, temperature=0.7, num_predict=-2, num_ctx=32_000, top_p=0.8)
#     try:
#         result = agent.run_workflow(question)
#         logger.info(f"Result for model {model}: {result}")
#     except Exception as e:
#         logger.error(f"Error occurred while running agent with model {model}: {e}")