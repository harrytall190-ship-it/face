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
import math

# Try to import dlib, but handle it gracefully if not available
try:
    import dlib
    _dlib_available = True
except ImportError:
    _dlib_available = False

try:
    import deepface
    from deepface import DeepFace
except ImportError:
    pass

# Tri-Engine Analysis Module
# Integrates MediaPipe, Dlib, and DeepFace for robust facial analysis

# MediaPipe setup
MODEL_URL = "https://storage.googleapis.com/mediapipe-assets/face_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")

# Dlib setup
DLIB_MODEL_PATH = os.path.join(os.path.dirname(__file__), "shape_predictor_68_face_landmarks.dat")

# Global instances
_mediapipe_landmarker: Optional[FaceLandmarker] = None
_dlib_detector = None
_dlib_predictor = None

# Note: _dlib_available is already defined at module level above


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


def _ensure_dlib_model():
    """Check if Dlib model exists and return path, but don't raise error"""
    if not os.path.exists(DLIB_MODEL_PATH):
        return None  # Return None instead of raising error
    return DLIB_MODEL_PATH


def _get_dlib_detector():
    global _dlib_detector, _dlib_available
    if _dlib_detector is None:
        if _dlib_available:
            try:
                _dlib_detector = dlib.get_frontal_face_detector()
            except Exception:
                _dlib_available = False
        else:
            return None
    return _dlib_detector


def _get_dlib_predictor():
    global _dlib_predictor, _dlib_available
    if _dlib_predictor is None:
        if _dlib_available:
            model_path = _ensure_dlib_model()
            if model_path is not None:
                try:
                    _dlib_predictor = dlib.shape_predictor(model_path)
                except Exception:
                    _dlib_available = False
            else:
                # Mark Dlib as unavailable if model doesn't exist
                _dlib_available = False
        else:
            return None
    return _dlib_predictor


class TriEngineFaceAnalyzer:
    """Hybrid Tri-Engine Face Analysis combining MediaPipe, Dlib, and DeepFace"""
    
    def __init__(self):
        self.mediapipe_landmarker = _get_mediapipe_landmarker()
        self.dlib_detector = _get_dlib_detector()
        self.dlib_predictor = _get_dlib_predictor()
    
    def detect_face_deepface(self, image: np.ndarray) -> bool:
        """Use DeepFace to detect faces as a fallback, especially effective for extreme profiles"""
        try:
            # Import here to avoid overhead if not used
            from deepface import DeepFace
            # Convert BGR to RGB for DeepFace
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            # Use extract_faces for just detection, which is much faster than analyze()
            results = DeepFace.extract_faces(rgb_image, enforce_detection=False, detector_backend='opencv')
            return len(results) > 0 and results[0].get('confidence', 0) > 0.3
        except Exception:
            return False
    
    def extract_mediapipe_landmarks(self, image: np.ndarray) -> Optional[np.ndarray]:
        """Extract 468 landmarks using MediaPipe"""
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
                        pts.append((lm.x * w, lm.y * h, lm.z * w if hasattr(lm, 'z') else 0.0)) # Safety check for z
                    return np.array(pts)
            
            # Step 2: If everything failed, try flipping the image (useful for some profile views)
            flipped = cv2.flip(image, 1) # Flip horizontally
            rgb_flipped = cv2.cvtColor(flipped, cv2.COLOR_BGR2RGB)
            mp_image_flipped = Image(image_format=ImageFormat.SRGB, data=rgb_flipped)
            result_flipped = self.mediapipe_landmarker.detect(mp_image_flipped)
            
            if result_flipped.face_landmarks:
                landmark_list = result_flipped.face_landmarks[0]
                h, w, _ = image.shape
                pts = []
                for lm in landmark_list:
                    # Mirror the x coordinate back
                    pts.append(((1.0 - lm.x) * w, lm.y * h, lm.z * w if hasattr(lm, 'z') else 0.0))
                return np.array(pts)
                
        except Exception as e:
            print(f"MediaPipe error: {e}")
            pass
        return None
    
    def extract_dlib_landmarks(self, image: np.ndarray) -> Optional[np.ndarray]:
        """Extract 68 landmarks using Dlib for precision geometry"""
        global _dlib_available
        
        # Check if Dlib is available
        if _dlib_available is False:
            return None
        
        # Check if Dlib predictor is initialized
        if self.dlib_predictor is None:
            return None
        
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = self.dlib_detector(gray)
            
            if len(faces) == 0:
                return None
            
            # Get the largest face
            face = max(faces, key=lambda rect: rect.width() * rect.height())
            shape = self.dlib_predictor(gray, face)
            
            # Convert to numpy array
            landmarks = np.zeros((68, 2))
            for i in range(68):
                landmarks[i] = (shape.part(i).x, shape.part(i).y)
            
            # Mark Dlib as available if we got here
            _dlib_available = True
            return landmarks
        except Exception as e:
            # Mark Dlib as unavailable if there's an error
            _dlib_available = False
            print(f"Dlib not available: {e}")
            return None
    
    def classify_view_angle(self, mediapipe_landmarks: Optional[np.ndarray], 
                          dlib_landmarks: Optional[np.ndarray]) -> str:
        """Automatically classify view angle using head pose estimation"""
        if mediapipe_landmarks is not None and mediapipe_landmarks.shape[0] >= 468:
            # Use MediaPipe landmarks for head pose estimation
            # Key points: nose tip (1), left eye outer (33), right eye outer (263), chin (152)
            nose_tip = mediapipe_landmarks[1][:2]
            left_eye = mediapipe_landmarks[33][:2]
            right_eye = mediapipe_landmarks[263][:2]
            chin = mediapipe_landmarks[152][:2]
            
            # Calculate horizontal symmetry
            mid_x = nose_tip[0]
            left_distance = abs(left_eye[0] - mid_x)
            right_distance = abs(right_eye[0] - mid_x)
            
            # Determine view based on eye visibility and symmetry
            if abs(left_distance - right_distance) < 20:  # Symmetric
                return "front"
            elif left_distance > right_distance:  # Left profile (right eye more visible)
                return "left_profile"
            else:  # Right profile (left eye more visible)
                return "right_profile"
        
        elif dlib_landmarks is not None and dlib_landmarks.shape[0] >= 68:
            # Use Dlib landmarks as fallback
            # Key points: nose tip (30), left eye outer (36), right eye outer (45), chin (8)
            nose_tip = dlib_landmarks[30]
            left_eye = dlib_landmarks[36]
            right_eye = dlib_landmarks[45]
            chin = dlib_landmarks[8]
            
            # Calculate horizontal symmetry
            mid_x = nose_tip[0]
            left_distance = abs(left_eye[0] - mid_x)
            right_distance = abs(right_eye[0] - mid_x)
            
            if abs(left_distance - right_distance) < 20:
                return "front"
            elif left_distance > right_distance:
                return "left_profile"
            else:
                return "right_profile"
        
        return "unknown"
    
    def compute_mediapipe_metrics(self, landmarks: np.ndarray) -> Dict[str, float]:
        """Compute MediaPipe-based symmetry and ratio metrics (normalized 0-1)"""
        if landmarks.shape[0] < 468:
            return {}

        left_eye = landmarks[33]
        right_eye = landmarks[263]
        left_jaw = landmarks[234]
        right_jaw = landmarks[454]
        nose_tip = landmarks[1]

        # face dimensions
        face_height = np.linalg.norm(landmarks[10] - landmarks[152])  # forehead to chin
        face_width = np.linalg.norm(left_jaw - right_jaw)
        
        # midline x coordinate
        mid_x = nose_tip[0]

        # Normalized Symmetry: 1.0 is perfect symmetry, 0.0 is significant asymmetry
        # We calculate the deviation relative to face width
        eye_diff = abs((left_eye[0] - mid_x) - (mid_x - right_eye[0]))
        eye_symmetry = max(0.0, 1.0 - (eye_diff / (face_width * 0.1))) # 10% face width diff is '0'
        
        jaw_diff = abs((left_jaw[0] - mid_x) - (mid_x - right_jaw[0]))
        jaw_symmetry = max(0.0, 1.0 - (jaw_diff / (face_width * 0.1)))

        # Golden Ratio Score: 1.0 is perfect (1.618), 0.0 is far off
        ratio = face_height / face_width
        golden_ratio_score = max(0.0, 1.0 - abs(ratio - 1.618) / 0.5)

        eye_center = (left_eye + right_eye) / 2
        eye_to_face_val = np.linalg.norm(eye_center - nose_tip) / face_height
        # Ideal eye-to-face is approx 0.3-0.4
        eye_to_face_score = max(0.0, 1.0 - abs(eye_to_face_val - 0.35) / 0.2)

        return {
            "eye_symmetry": float(eye_symmetry),
            "jaw_symmetry": float(jaw_symmetry),
            "golden_ratio_score": float(golden_ratio_score),
            "eye_to_face_ratio": float(eye_to_face_score),
        }
    
    def compute_dlib_metrics(self, landmarks: np.ndarray) -> Dict[str, float]:
        """Compute Dlib-based precision geometry metrics"""
        if landmarks.shape[0] < 68:
            return {}

        # Dlib 68-point landmarks mapping
        # Eyes: 36-41 (left), 42-47 (right)
        # Nose: 27-35
        # Mouth: 48-67
        # Jaw: 0-16
        
        # Eye corners
        left_eye_outer = landmarks[36]
        left_eye_inner = landmarks[39]
        right_eye_outer = landmarks[45]
        right_eye_inner = landmarks[42]
        
        # Nose and mouth
        nose_tip = landmarks[30]
        nose_base = landmarks[27]
        mouth_left = landmarks[48]
        mouth_right = landmarks[54]
        chin = landmarks[8]
        
        # Jaw points
        jaw_left = landmarks[0]
        jaw_right = landmarks[16]

        # Calculate normalized symmetry scores (0-1, where 1 is perfect symmetry)
        # Eye symmetry
        left_eye_width = np.linalg.norm(left_eye_outer - left_eye_inner)
        right_eye_width = np.linalg.norm(right_eye_outer - right_eye_inner)
        eye_symmetry = 1.0 - abs(left_eye_width - right_eye_width) / max(left_eye_width, right_eye_width)
        
        # Interocular distance vs face width ratio (Golden Ratio approximation)
        interocular_distance = np.linalg.norm(left_eye_inner - right_eye_inner)
        face_width = np.linalg.norm(jaw_left - jaw_right)
        golden_ratio_score = 1.0 - abs((interocular_distance / face_width) - 0.36)  # Target ~36% of face width
        
        # Vertical proportions
        face_height = np.linalg.norm(nose_base - chin)
        eye_to_mouth = np.linalg.norm((left_eye_inner + right_eye_inner) / 2 - (mouth_left + mouth_right) / 2)
        vertical_balance = 1.0 - abs((eye_to_mouth / face_height) - 0.35)  # Target ~35% from eyes to mouth
        
        # Jaw symmetry
        jaw_symmetry = 1.0 - abs(np.linalg.norm(jaw_left - chin) - np.linalg.norm(jaw_right - chin)) / max(
            np.linalg.norm(jaw_left - chin), np.linalg.norm(jaw_right - chin)
        )

        return {
            "dlib_eye_symmetry": float(max(0, min(1, eye_symmetry))),
            "dlib_jaw_symmetry": float(max(0, min(1, jaw_symmetry))),
            "dlib_golden_ratio": float(max(0, min(1, golden_ratio_score))),
            "dlib_vertical_balance": float(max(0, min(1, vertical_balance))),
        }
    
    def compute_profile_metrics(self, landmarks: np.ndarray, view_type: str) -> Dict[str, float]:
        """Compute profile-specific metrics using Dlib landmarks"""
        if landmarks.shape[0] < 68 or view_type not in ["left_profile", "right_profile"]:
            return {}

        # Dlib landmarks for profile analysis
        nose_tip = landmarks[30]
        subnasale = landmarks[33]  # Columella-lip junction
        upper_lip = landmarks[62]  # Upper lip peak
        lower_lip = landmarks[66]  # Lower lip peak
        chin = landmarks[8]
        philtrum = landmarks[34]   # Philtrum

        # Work in 2D (x, y) image coordinates
        nose_tip_2d = nose_tip
        subnasale_2d = subnasale
        upper_lip_2d = upper_lip
        lower_lip_2d = lower_lip
        chin_2d = chin
        philtrum_2d = philtrum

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
    
    def draw_tri_engine_landmarks(self, image: np.ndarray, mediapipe_landmarks: Optional[np.ndarray], 
                                dlib_landmarks: Optional[np.ndarray]) -> np.ndarray:
        """Draw landmarks from all three engines on the image with highlighted key points"""
        annotated_image = image.copy()
        h, w, _ = image.shape
        
        # Draw MediaPipe landmarks (468 points) in faint green
        if mediapipe_landmarks is not None:
            for i, (lx, ly, lz) in enumerate(mediapipe_landmarks):
                if 0 <= lx < w and 0 <= ly < h:
                    cv2.circle(annotated_image, (int(lx), int(ly)), 1, (0, 150, 0), -1)
        
        # Highlight SIGNIFICANT landmarks (Larger points)
        # MediaPipe Indices: Nose bridge (168), Nose tip (1), Chin (152), 
        # Left eye corner (33), Right eye corner (263), Left mouth (61), Right mouth (291)
        significant_points = {
            "Nose Tip": (1, (0, 0, 255)),     # Red
            "Chin": (152, (255, 255, 0)),     # Cyan
            "Left Eye": (33, (255, 0, 0)),    # Blue
            "Right Eye": (263, (255, 0, 0)),  # Blue
            "Left Mouth": (61, (255, 0, 255)),# Magenta
            "Right Mouth": (291, (255, 0, 255))# Magenta
        }
        
        if mediapipe_landmarks is not None:
            for name, (idx, color) in significant_points.items():
                if idx < len(mediapipe_landmarks):
                    lx, ly, _ = mediapipe_landmarks[idx]
                    if 0 <= lx < w and 0 <= ly < h:
                        # Draw large outer circle
                        cv2.circle(annotated_image, (int(lx), int(ly)), 5, (255, 255, 255), -1)
                        # Draw colored inner circle
                        cv2.circle(annotated_image, (int(lx), int(ly)), 3, color, -1)
                        # Add label
                        cv2.putText(annotated_image, name[0], (int(lx)+5, int(ly)-5), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)

        # Draw Dlib landmarks (68 points) in blue
        if dlib_landmarks is not None:
            for lx, ly in dlib_landmarks:
                if 0 <= lx < w and 0 <= ly < h:
                    cv2.circle(annotated_image, (int(lx), int(ly)), 2, (150, 0, 0), -1)
        
        return annotated_image
    
    def analyze_image(self, image: np.ndarray) -> Dict[str, Any]:
        """Complete Tri-Engine analysis of a single image"""
        results = {
            "view_classification": "unknown",
            "mediapipe_landmarks": None,
            "dlib_landmarks": None,
            "mediapipe_metrics": {},
            "dlib_metrics": {},
            "profile_metrics": {},
            "detection_confidence": 0.0,
            "annotated_image": None
        }
        
        # Step 1: Detect landmarks
        # MediaPipe is fast and good for frontal views
        mediapipe_landmarks = self.extract_mediapipe_landmarks(image)
        if mediapipe_landmarks is not None:
            results["mediapipe_landmarks"] = mediapipe_landmarks
            results["detection_confidence"] = 0.8

        # Dlib is good for both frontal and profile precision
        dlib_landmarks = self.extract_dlib_landmarks(image)
        if dlib_landmarks is not None:
            results["dlib_landmarks"] = dlib_landmarks
            # Increase confidence if both engines agree
            results["detection_confidence"] = 0.9 if results["mediapipe_landmarks"] is not None else 0.7
        
        # Determine view angle early to decide if we need deepface fallback
        if mediapipe_landmarks is not None or dlib_landmarks is not None:
            results["view_classification"] = self.classify_view_angle(mediapipe_landmarks, dlib_landmarks)
        
        # If both precision engines failed, try DeepFace as a last resort (enables Vision-Only fallback)
        if results["detection_confidence"] == 0:
            if self.detect_face_deepface(image):
                results["detection_confidence"] = 0.5
                results["view_classification"] = "unknown" # Let Groq vision classify
        
        if results["detection_confidence"] == 0:
            return results  # No face detected
        
        # Step 3: Compute metrics
        if mediapipe_landmarks is not None:
            results["mediapipe_metrics"] = self.compute_mediapipe_metrics(mediapipe_landmarks)
        
        if dlib_landmarks is not None:
            results["dlib_metrics"] = self.compute_dlib_metrics(dlib_landmarks)
            # Compute profile metrics if it's a profile view
            if results["view_classification"] in ["left_profile", "right_profile"]:
                results["profile_metrics"] = self.compute_profile_metrics(dlib_landmarks, results["view_classification"])
        
        # Step 4: Generate annotated image
        results["annotated_image"] = self.draw_tri_engine_landmarks(
            image, mediapipe_landmarks, dlib_landmarks
        )
        
        return results


# Global Tri-Engine analyzer instance
_tri_engine_analyzer = None

def get_tri_engine_analyzer() -> TriEngineFaceAnalyzer:
    global _tri_engine_analyzer
    if _tri_engine_analyzer is None:
        _tri_engine_analyzer = TriEngineFaceAnalyzer()
    return _tri_engine_analyzer