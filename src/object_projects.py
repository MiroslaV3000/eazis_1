from src.classes.qdrant_manager import QdrantManager
from src.classes.search_evaluator import SearchEvaluator
import logging



logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("app.log"),
        logging.StreamHandler()
    ]
)


logger = logging.getLogger("server")
qdrant_manager = QdrantManager()
search_evaluator = SearchEvaluator(qdrant_manager)

