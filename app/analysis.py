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
from typing import Optional

MODEL_URL = "https://storage.googleapis.com/mediapipe-assets/face_landmarker.task"
MODEL_PATH = os.path.join(os.path.dirname(__file__), "face_landmarker.task")


# lazily initialise the FaceLandmarker instance
_landmarker: Optional[FaceLandmarker] = None


def _ensure_model():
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


def _get_landmarker():
    global _landmarker
    if _landmarker is None:
        model_file = _ensure_model()
        options = FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_file),
            running_mode=RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.3,
            min_face_presence_confidence=0.3,
        )
        _landmarker = FaceLandmarker.create_from_options(options)
    return _landmarker


def extract_landmarks(image: np.ndarray):
    """Run MediaPipe Face Landmarker on an image and return pixel coords array."""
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
    
    # Try different brightness/contrast adjustments
    try:
        brightness_adjusted = cv2.convertScaleAbs(image, alpha=1.2, beta=10)
        processed_images.append(brightness_adjusted)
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
        landmarker = _get_landmarker()
        
        # Try with different confidence thresholds for better detection
        result = landmarker.detect(mp_image)
        
        # If no face detected with default settings, try with lower confidence
        if not result.face_landmarks:
            # Try again with even lower confidence for profile views
            try:
                # Create a new landmarker with lower confidence for profile detection
                model_file = _ensure_model()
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
    
    return None


def compute_basic_metrics(landmarks: np.ndarray):
    """Compute simple symmetry and ratio metrics given 468 landmarks."""
    # pick some representative points
    # left eye outer corner: landmark 33, right eye outer corner: 263
    # jawline left: 234, right: 454
    # nose tip: 1 (approx midline)
    if landmarks.shape[0] < 468:
        return {}

    left_eye = landmarks[33]
    right_eye = landmarks[263]
    left_jaw = landmarks[234]
    right_jaw = landmarks[454]
    nose_tip = landmarks[1]

    # midline x coordinate
    mid_x = nose_tip[0]

    eye_symmetry = abs((left_eye[0] - mid_x) - (mid_x - right_eye[0]))
    jaw_symmetry = abs((left_jaw[0] - mid_x) - (mid_x - right_jaw[0]))

    face_height = np.linalg.norm(landmarks[10] - landmarks[152])  # forehead to chin
    face_width = np.linalg.norm(left_jaw - right_jaw)
    golden_ratio_score = abs((face_height / face_width) - 1.618)

    eye_center = (left_eye + right_eye) / 2
    eye_to_face = np.linalg.norm(eye_center - nose_tip) / face_height

    return {
        "eye_symmetry": float(eye_symmetry),
        "jaw_symmetry": float(jaw_symmetry),
        "golden_ratio_score": float(golden_ratio_score),
        "eye_to_face_ratio": float(eye_to_face),
    }


def compute_profile_metrics(landmarks: np.ndarray):
    """Compute simple profile-specific metrics such as E-line and nasolabial angle.

    These are coarse geometric approximations based on 2D landmark positions and are
    intended for relative comparison across views, not for clinical diagnosis.
    """
    if landmarks.shape[0] < 468:
        return {}

    # Use more precise landmark points for profile analysis
    # Note: These landmark indices are based on MediaPipe Face Mesh topology
    nose_tip = landmarks[1]      # nasal tip (approximate)
    subnasale = landmarks[2]     # subnasale (columella-lip junction)
    upper_lip = landmarks[13]    # upper lip peak
    lower_lip = landmarks[14]    # lower lip peak  
    chin = landmarks[152]        # soft tissue pogonion / chin
    
    # Additional reference points for better accuracy
    philtrum = landmarks[0]      # philtrum (midpoint between nose and upper lip)
    menton = landmarks[199]      # menton (lowest point of chin)

    # Work in 2D (x, y) image coordinates
    nose_tip_2d = nose_tip[:2]
    subnasale_2d = subnasale[:2]
    upper_lip_2d = upper_lip[:2]
    lower_lip_2d = lower_lip[:2]
    chin_2d = chin[:2]
    philtrum_2d = philtrum[:2]
    menton_2d = menton[:2]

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
    # Lips should ideally fall on this line
    e_line_upper_lip = _point_to_line_distance(upper_lip_2d, subnasale_2d, chin_2d)
    e_line_lower_lip = _point_to_line_distance(lower_lip_2d, subnasale_2d, chin_2d)
    
    # Alternative E-line using nose tip to menton for comparison
    e_line_alt_upper = _point_to_line_distance(upper_lip_2d, nose_tip_2d, menton_2d)
    e_line_alt_lower = _point_to_line_distance(lower_lip_2d, nose_tip_2d, menton_2d)

    # Nasolabial angle: angle between nose tip→subnasale and subnasale→upper lip vectors
    # This is more anatomically accurate than using nose tip directly
    v1 = subnasale_2d - nose_tip_2d  # columella direction
    v2 = upper_lip_2d - subnasale_2d  # philtrum direction
    denom = (np.linalg.norm(v1) * np.linalg.norm(v2))
    if denom == 0:
        nasolabial_angle = 0.0
    else:
        cos_theta = np.clip(np.dot(v1, v2) / denom, -1.0, 1.0)
        nasolabial_angle = float(np.degrees(np.arccos(cos_theta)))

    # Additional profile angle: facial convexity angle
    # Angle between nose tip→subnasale and subnasale→chin vectors
    v3 = chin_2d - subnasale_2d
    denom2 = (np.linalg.norm(v1) * np.linalg.norm(v3))
    if denom2 == 0:
        facial_convexity = 0.0
    else:
        cos_theta2 = np.clip(np.dot(v1, v3) / denom2, -1.0, 1.0)
        facial_convexity = float(np.degrees(np.arccos(cos_theta2)))

    return {
        "e_line_upper_lip_distance": float(e_line_upper_lip),
        "e_line_lower_lip_distance": float(e_line_lower_lip),
        "e_line_alt_upper_lip_distance": float(e_line_alt_upper),
        "e_line_alt_lower_lip_distance": float(e_line_alt_lower),
        "nasolabial_angle_degrees": float(nasolabial_angle),
        "facial_convexity_angle_degrees": float(facial_convexity),
        "profile_quality_score": float(1.0 / (1.0 + e_line_upper_lip + e_line_lower_lip))  # Simple quality metric
    }


def draw_landmarks_on_image(image: np.ndarray, landmarks: np.ndarray) -> np.ndarray:
    """Draw the 468 face landmarks on a copy of the image using MediaPipe drawing utils."""
    try:
        # Try using MediaPipe Tasks drawing utils first
        from mediapipe.tasks.python.components.containers import landmark as landmark_module
        from mediapipe.tasks.python.vision import drawing_utils as tasks_drawing_utils
        from mediapipe.tasks.python.vision import drawing_styles as tasks_drawing_styles
        from mediapipe.tasks.python.vision import face_landmarker as tasks_face_landmarker

        annotated_image = image.copy()
        h, w, _ = image.shape

        # Build list of NormalizedLandmark (x, y in [0, 1])
        landmark_list = [
            landmark_module.NormalizedLandmark(
                x=float(lm[0] / w),
                y=float(lm[1] / h),
                z=float(lm[2] / w),
            )
            for lm in landmarks
        ]

        tasks_drawing_utils.draw_landmarks(
            image=annotated_image,
            landmark_list=landmark_list,
            connections=tasks_face_landmarker.FaceLandmarksConnections.FACE_LANDMARKS_TESSELATION,
            landmark_drawing_spec=None,
            connection_drawing_spec=tasks_drawing_styles.get_default_face_mesh_tesselation_style(),
        )

        return annotated_image
    except ImportError:
        # Fallback to traditional MediaPipe drawing utils
        import mediapipe as mp
        
        annotated_image = image.copy()
        h, w, _ = image.shape
        
        # Draw landmarks manually using traditional approach
        for i, (x, y, z) in enumerate(landmarks):
            # Draw point
            cv2.circle(annotated_image, (int(x), int(y)), 1, (0, 255, 0), -1)
            
            # Draw some key connections for visibility
            if i < len(landmarks) - 1:
                # Connect to next landmark (simplified connection logic)
                next_point = landmarks[i + 1]
                cv2.line(annotated_image, (int(x), int(y)), (int(next_point[0]), int(next_point[1])), (0, 255, 0), 1)
        
        return annotated_image
