import os
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.vision import (
    FaceLandmarkerOptions,
    FaceLandmarker,
    RunningMode,
)
from mediapipe.tasks.python.core.base_options import BaseOptions
from mediapipe import Image, ImageFormat
from typing import Optional, Dict, Any, List, Tuple

# Try to import deepface, but handle it gracefully if not available
try:
    import deepface
    from deepface import DeepFace
    _deepface_available = True
except ImportError:
    _deepface_available = False

# Simplified Analysis Module - MediaPipe + DeepFace only (no Dlib dependency)

# MediaPipe setup
MODEL_URL = "https://storage.googleapis.com/mediapipe-assets/face_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")

# Global instances
_mediapipe_landmarker: Optional[FaceLandmarker] = None


def _ensure_mediapipe_model():
    """Download the face landmarker model if it isn't already present."""
    if os.path.exists(MODEL_PATH):
        return MODEL_PATH
    try:
        import requests
    except ImportError:
        raise RuntimeError("requests library required to download MediaPipe model")
    resp = requests.get(MODEL_URL)
    if resp.status_code != 200:
        raise RuntimeError(f"Failed to download model: {resp.status_code}")
    with open(MODEL_PATH, "wb") as f:
        f.write(resp.content)
    return MODEL_PATH


def _get_mediapipe_landmarker():
    global _mediapipe_landmarker
    if _mediapipe_landmarker is None:
        model_file = _ensure_mediapipe_model()
        options = FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_file),
            running_mode=RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.3,
            min_face_presence_confidence=0.3,
        )
        _mediapipe_landmarker = FaceLandmarker.create_from_options(options)
    return _mediapipe_landmarker


class SimpleFaceAnalyzer:
    """Simplified Face Analysis using MediaPipe + DeepFace only"""
    
    def __init__(self):
        self.mediapipe_landmarker = _get_mediapipe_landmarker()
    
    def detect_face_deepface(self, image: np.ndarray) -> bool:
        """Use DeepFace to detect faces, especially effective for extreme profiles"""
        # Check if DeepFace is available
        if not _deepface_available:
            return False
            
        try:
            # Convert BGR to RGB for DeepFace
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            result = DeepFace.analyze(rgb_image, actions=['age', 'gender', 'race'], enforce_detection=False)
            return len(result) > 0 and result[0].get('face_confidence', 0) > 0.5
        except Exception:
            return False
    
    def extract_mediapipe_landmarks(self, image: np.ndarray) -> Optional[np.ndarray]:
        """Extract 468 landmarks using MediaPipe with enhanced detection"""
        try:
            # Preprocess image for better detection
            processed_images = [image]
            
            # Try different preprocessing techniques
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Try histogram equalization for better contrast
            try:
                equalized = cv2.equalizeHist(gray)
                equalized_bgr = cv2.cvtColor(equalized, cv2.COLOR_GRAY2BGR)
                processed_images.append(equalized_bgr)
            except:
                pass
            
            # Try CLAHE (Contrast Limited Adaptive Histogram Equalization)
            try:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
                clahe_img = clahe.apply(gray)
                clahe_bgr = cv2.cvtColor(clahe_img, cv2.COLOR_GRAY2BGR)
                processed_images.append(clahe_bgr)
            except:
                pass
            
            # Try with original image first, then with preprocessing
            for img in processed_images:
                # convert BGR (cv2) to RGB
                rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                mp_image = Image(
                    image_format=ImageFormat.SRGB,
                    data=rgb,
                )
                
                # Try with different confidence thresholds for better detection
                result = self.mediapipe_landmarker.detect(mp_image)
                
                # If no face detected with default settings, try with lower confidence
                if not result.face_landmarks:
                    # Try again with even lower confidence for profile views
                    try:
                        # Create a new landmarker with lower confidence for profile detection
                        model_file = _ensure_mediapipe_model()
                        options = FaceLandmarkerOptions(
                            base_options=BaseOptions(model_asset_path=model_file),
                            running_mode=RunningMode.IMAGE,
                            num_faces=1,
                            min_face_detection_confidence=0.2,  # Lower for profile detection
                            min_face_presence_confidence=0.2,
                        )
                        profile_landmarker = FaceLandmarker.create_from_options(options)
                        result = profile_landmarker.detect(mp_image)
                    except Exception:
                        pass
                
                if result.face_landmarks:
                    # take first face; face_landmarks[0] is already List[NormalizedLandmark]
                    landmark_list = result.face_landmarks[0]
                    h, w, _ = image.shape
                    pts = []
                    for lm in landmark_list:
                        pts.append((lm.x * w, lm.y * h, lm.z * w))
                    return np.array(pts)
        except Exception:
            pass
        return None
    
    def compute_mediapipe_metrics(self, landmarks: np.ndarray) -> Dict[str, float]:
        """Compute MediaPipe-based symmetry and ratio metrics with normalization"""
        if landmarks.shape[0] < 468:
            return {}

        left_eye = landmarks[33]
        right_eye = landmarks[263]
        left_jaw = landmarks[234]
        right_jaw = landmarks[454]
        nose_tip = landmarks[1]

        # midline x coordinate
        mid_x = nose_tip[0]

        # Calculate raw distances
        eye_symmetry_raw = abs((left_eye[0] - mid_x) - (mid_x - right_eye[0]))
        jaw_symmetry_raw = abs((left_jaw[0] - mid_x) - (mid_x - right_jaw[0]))

        face_height = np.linalg.norm(landmarks[10] - landmarks[152])  # forehead to chin
        face_width = np.linalg.norm(left_jaw - right_jaw)
        golden_ratio_raw = abs((face_height / face_width) - 1.618)

        eye_center = (left_eye + right_eye) / 2
        eye_to_face_raw = np.linalg.norm(eye_center - nose_tip) / face_height

        # Normalize to 0-1 scale (1.0 = perfect)
        # For symmetry, smaller is better
        max_symmetry = max(face_width * 0.1, 50)  # Reasonable maximum asymmetry
        eye_symmetry = max(0.0, min(1.0, 1.0 - (eye_symmetry_raw / max_symmetry)))
        jaw_symmetry = max(0.0, min(1.0, 1.0 - (jaw_symmetry_raw / max_symmetry)))
        
        # For golden ratio, closer to 0 is better
        max_golden_deviation = 0.5  # Reasonable maximum deviation
        golden_ratio_score = max(0.0, min(1.0, 1.0 - (golden_ratio_raw / max_golden_deviation)))
        
        # For eye-to-face ratio, use a reasonable range
        ideal_eye_to_face = 0.35  # Approximate ideal ratio
        max_eye_deviation = 0.15
        eye_to_face_score = max(0.0, min(1.0, 1.0 - (abs(eye_to_face_raw - ideal_eye_to_face) / max_eye_deviation)))

        return {
            "eye_symmetry": float(eye_symmetry),
            "jaw_symmetry": float(jaw_symmetry),
            "golden_ratio_score": float(golden_ratio_score),
            "eye_to_face_ratio": float(eye_to_face_score),
        }
    
    def compute_profile_metrics(self, landmarks: np.ndarray, view_type: str) -> Dict[str, float]:
        """Compute profile-specific metrics using MediaPipe landmarks (approximation)"""
        if landmarks.shape[0] < 468 or view_type not in ["left_profile", "right_profile"]:
            return {}

        # Use MediaPipe landmarks for profile analysis (approximation of Dlib points)
        nose_tip = landmarks[1]      # nasal tip (approximate)
        subnasale = landmarks[2]     # subnasale (columella-lip junction)
        upper_lip = landmarks[13]    # upper lip peak
        lower_lip = landmarks[14]    # lower lip peak  
        chin = landmarks[152]        # soft tissue pogonion / chin
        
        # Work in 2D (x, y) image coordinates
        nose_tip_2d = nose_tip[:2]
        subnasale_2d = subnasale[:2]
        upper_lip_2d = upper_lip[:2]
        lower_lip_2d = lower_lip[:2]
        chin_2d = chin[:2]

        # Helper: distance from point to line defined by two points (in 2D)
        def _point_to_line_distance(point: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
            ab = b - a
            denom = np.linalg.norm(ab)
            if denom == 0:
                return 0.0
            return float(
                np.abs(np.cross(ab, a - point)) / denom
            )

        # E-line calculation using Ricketts' method: line from subnasale to soft tissue pogonion
        e_line_upper_lip = _point_to_line_distance(upper_lip_2d, subnasale_2d, chin_2d)
        e_line_lower_lip = _point_to_line_distance(lower_lip_2d, subnasale_2d, chin_2d)

        # Nasolabial angle: angle between nose tip→subnasale and subnasale→upper lip vectors
        v1 = subnasale_2d - nose_tip_2d  # columella direction
        v2 = upper_lip_2d - subnasale_2d  # philtrum direction
        denom = (np.linalg.norm(v1) * np.linalg.norm(v2))
        if denom == 0:
            nasolabial_angle = 0.0
        else:
            cos_theta = np.clip(np.dot(v1, v2) / denom, -1.0, 1.0)
            nasolabial_angle = float(np.degrees(np.arccos(cos_theta)))

        # Normalize E-line distances (smaller is better, closer to ideal)
        e_line_score = 1.0 / (1.0 + e_line_upper_lip + e_line_lower_lip)

        return {
            f"{view_type}_e_line_upper_lip_distance": float(e_line_upper_lip),
            f"{view_type}_e_line_lower_lip_distance": float(e_line_lower_lip),
            f"{view_type}_nasolabial_angle_degrees": float(nasolabial_angle),
            f"{view_type}_e_line_score": float(e_line_score),
        }
    
    def draw_landmarks_on_image(self, image: np.ndarray, landmarks: Optional[np.ndarray]) -> np.ndarray:
        """Draw MediaPipe landmarks on the image"""
        annotated_image = image.copy()
        h, w, _ = image.shape
        
        # Draw MediaPipe landmarks (468 points) in green
        if landmarks is not None:
            for i, (x, y, z) in enumerate(landmarks):
                if 0 <= x < w and 0 <= y < h:
                    cv2.circle(annotated_image, (int(x), int(y)), 1, (0, 255, 0), -1)
                    # Draw some key connections for visibility
                    if i < len(landmarks) - 1:
                        next_point = landmarks[i + 1]
                        if 0 <= next_point[0] < w and 0 <= next_point[1] < h:
                            cv2.line(annotated_image, (int(x), int(y)), (int(next_point[0]), int(next_point[1])), (0, 255, 0), 1)
        
        return annotated_image
    
    def analyze_image(self, image: np.ndarray) -> Dict[str, Any]:
        """Complete simplified analysis of a single image"""
        results = {
            "view_classification": "unknown",
            "mediapipe_landmarks": None,
            "mediapipe_metrics": {},
            "profile_metrics": {},
            "detection_confidence": 0.0,
            "annotated_image": None
        }
        
        # Step 1: Try MediaPipe detection first
        mediapipe_landmarks = self.extract_mediapipe_landmarks(image)
        deepface_detected = self.detect_face_deepface(image)
        
        # Determine detection confidence and best landmarks
        if mediapipe_landmarks is not None:
            results["mediapipe_landmarks"] = mediapipe_landmarks
            results["detection_confidence"] = 0.8
        elif deepface_detected:
            results["detection_confidence"] = 0.5
        else:
            return results  # No face detected
        
        # Step 2: Classify view angle (simplified - based on upload order)
        # This will be overridden by the main.py logic
        
        # Step 3: Compute metrics
        if mediapipe_landmarks is not None:
            results["mediapipe_metrics"] = self.compute_mediapipe_metrics(mediapipe_landmarks)
            # Compute profile metrics if it's a profile view
            if results["view_classification"] in ["left_profile", "right_profile"]:
                results["profile_metrics"] = self.compute_profile_metrics(mediapipe_landmarks, results["view_classification"])
        
        # Step 4: Generate annotated image
        results["annotated_image"] = self.draw_landmarks_on_image(image, mediapipe_landmarks)
        
        return results


# Global simplified analyzer instance
_simple_analyzer = None

def get_simple_analyzer() -> SimpleFaceAnalyzer:
    global _simple_analyzer
    if _simple_analyzer is None:
        _simple_analyzer = SimpleFaceAnalyzer()
    return _simple_analyzer