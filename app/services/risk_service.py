import cv2
import numpy as np
import logging
from app.core.ml import get_ocr_model

logger = logging.getLogger(__name__)

class RiskService:
    def __init__(self):
        # Use Cached Singleton Model
        self.ocr = get_ocr_model()

    def is_blurry(self, image_path: str, threshold: float = 100.0) -> bool:
        """
        Check if image is blurry using Laplacian Variance.
        Return True if blurry (variance < threshold).
        """
        try:
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Could not read image: {image_path}")
            
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            score = cv2.Laplacian(gray, cv2.CV_64F).var()
            
            logger.info(f"Blur score for {image_path}: {score}")
            return score < threshold
        except Exception as e:
            logger.error(f"Error checking blur: {e}")
            raise
