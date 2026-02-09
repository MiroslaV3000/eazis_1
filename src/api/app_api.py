from fastapi import APIRouter, HTTPException


from src.object_projects import search_evaluator, qdrant_manager, logger


router = APIRouter(tags=["Search API"])



# Эндпоинт для QdrantManager - поиск
@router.get("/api/search")
async def search(query: str, limit: int = 10, score_threshold: float = 0.3, clean_query: bool = True):
    """
    Поиск документов по запросу (QdrantManager)
    """
    try:
        results = qdrant_manager.search(
            query=query,
            limit=limit,
            score_threshold=score_threshold,
            clean_query=clean_query
        )
        logger.info(f"Search results: {results}")
        return {
            "results": results,
            "total_found": len(results),
            "query": query,
            "status": "success"
        }
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при поиске: {str(e)}")


# Эндпоинт для SearchEvaluator - оценка качества

@router.get("/api/calculate")
async def calculate():
    logger.info("Calculate API is starting...")
    return search_evaluator.calculate()



