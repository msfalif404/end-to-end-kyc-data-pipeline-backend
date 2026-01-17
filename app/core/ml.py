from functools import lru_cache
from paddleocr import PaddleOCR
import logging

logger = logging.getLogger(__name__)

@lru_cache(maxsize=1)
def get_ocr_model() -> PaddleOCR:
    """
    Returns a cached instance of PaddleOCR.
    This ensures the model is loaded only once.
    """
    logger.info("Loading PaddleOCR model (Singleton)...")
    # Initializing with the same parameters used in services
    return PaddleOCR(lang='id', use_doc_orientation_classify=True)
