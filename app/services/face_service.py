import cv2
import logging
import os
from retinaface import RetinaFace
from deepface import DeepFace

logger = logging.getLogger(__name__)

class FaceService:
    def detect_and_crop(self, image_path: str, output_path: str) -> str:
        """
        Detect face using RetinaFace and save the cropped face.
        Returns the path to the cropped face or None if no face found.
        """
        try:
            # align=True aligns the face (eyes line up horizontally)
            faces = RetinaFace.extract_faces(img_path=image_path, align=True)
            
            if not faces or len(faces) == 0:
                logger.warning(f"No face detected in {image_path}")
                return None
            
            # Take the first face (assuming single person ID)
            # RetinaFace.extract_faces returns RGB numpy arrays
            face_img = faces[0]
            
            # Convert verification to BGR for OpenCV saving
            face_bgr = cv2.cvtColor(face_img, cv2.COLOR_RGB2BGR)
            
            cv2.imwrite(output_path, face_bgr)
            return output_path
            
        except Exception as e:
            logger.error(f"Face detection failed for {image_path}: {e}")
            raise

    def verify_faces(self, img1_path: str, img2_path: str) -> bool:
        """
        Compare two faces using DeepFace.
        Returns True if they match.
        """
        try:
            # enforce_detection=False because we already cropped the first one (ID), 
            # but the selfie might need detection. 
            # However, standard DeepFace.verify handles detection internally unless skipped.
            # ID card face is already cropped/aligned by detect_and_crop, so we can skip detection for it?
            # DeepFace.verify(img1_path, img2_path)
            
            # Using ArcFace as in the playground
            result = DeepFace.verify(
                img1_path,
                img2_path,
                model_name="ArcFace",
                detector_backend="retinaface", # Robust detection for the Selfie
                align=True
            )
            
            logger.info(f"Face Verification Result: {result}")
            return {
                "verified": result['verified'],
                "distance": result['distance'],
                "threshold": result['threshold']
            }
            
        except Exception as e:
            logger.error(f"Face verification failed: {e}")
            # If DeepFace fails to detect a face in the selfie, it might raise an error.
            # We treat this as "Not Verified" or Rethrow?
            # Let's rethrow so the upper layer handles it.
            raise
