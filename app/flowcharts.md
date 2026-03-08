# GlowUp AI Tri-Engine Architecture Flowcharts

## System Overview
```
User Uploads 3 Images (Front, Left Profile, Right Profile)
    ↓
FastAPI /analyze Endpoint
    ↓
Tri-Engine Detection Pipeline
    ↓
Multi-View Consensus Analysis
    ↓
Groq Vision + LLM Synthesis
    ↓
Streamlit Frontend Display
```

## Tri-Engine Detection Flow
```
Image Input
    ↓
DeepFace.analyze(enforce_detection=False)
    ↓
if DeepFace detects face:
    ↓
    MediaPipe FaceLandmarker (468 points)
    ↓
    if MediaPipe fails:
        ↓
        Dlib 68-point Model
        ↓
        if Dlib fails:
            ↓
            Vision-Only Mode
    ↓
Head Pose Estimation
    ↓
View Classification (Front/Left Profile/Right Profile)
    ↓
Metric Calculation (Normalized 0-1 scale)
    ↓
Conflict Resolution (>10% difference)
    ↓
Tri-Engine Confidence Score
```

## Metric Calculation Flow
```
Frontal View:
    ↓
MediaPipe Metrics:
    - Eye Symmetry (raw pixel distance)
    - Jaw Symmetry (raw pixel distance)
    - Golden Ratio Score (face height/width)
    - Eye to Face Ratio
    ↓
Dlib Metrics:
    - Eye Symmetry (normalized 0-1)
    - Jaw Symmetry (normalized 0-1)
    - Golden Ratio (interocular/face width)
    - Vertical Balance (eyes to mouth proportion)
    ↓
Conflict Resolution:
    if abs(MediaPipe - Dlib) > 0.1:
        flag conflict, take better score
    else:
        average both scores
    ↓
Normalized Frontal Analysis

Profile View:
    ↓
Dlib Profile Metrics:
    - Nasolabial Angle (degrees, ideal 90-110°)
    - E-Line Upper Lip Distance (pixels)
    - E-Line Lower Lip Distance (pixels)
    - E-Line Score (normalized)
    ↓
Profile Analysis with Clinical Standards
```

## Multi-View Consensus Flow
```
Three Views Analysis:
    ↓
Front View: Symmetry + Proportions
    Left Profile: Nasolabial + E-Line
    Right Profile: Nasolabial + E-Line
    ↓
Consensus Comparison:
    - Compare Front vs Profiles for jawline
    - Profile views override blurry frontal
    - Ignore features in only one view (lighting artifacts)
    ↓
Unified Assessment:
    - Eliminate uncertainty
    - Use consensus findings only
    - Clinical terminology only
```

## Groq Integration Flow
```
Multi-Image Vision Analysis:
    ↓
Groq Vision Model (llama-4-scout-17b-16e-instruct)
    ↓
Prompt Structure:
    "Identify Front/Left/Right views
    Compare all three systematically
    IGNORE features in only ONE image
    ONLY report consensus features
    Focus on permanent structure, not temporary conditions
    Provide clinical, objective assessment"
    ↓
Vision Description Output
    ↓
Ragie Retrieval:
    Query: "Grooming advice for [vision description]"
    Top 5 chunks retrieved
    ↓
LLM Synthesis:
    Model: llama-3.3-70b-versatile
    Input: Tri-Engine metrics + Vision description + Ragie advice
    Output: Structured markdown Glow-Up Plan
```

## Frontend Display Flow
```
Streamlit Tabs:
    ↓
Tab 1: Upload & Analyze
    - File uploader (3+ images required)
    - Preview first image
    - Analyze button with Tri-Engine label
    
Tab 2: Analysis Results
    - Tri-Engine Confidence Score
    - Detection Summary (per view)
    - Frontal Analysis (st.metric components)
    - Profile Analysis (clinical values with ideal ranges)
    - Visual Analysis (Groq Vision output)
    - Retrieved Advice (Ragie snippets)
    - Glow-Up Plan (markdown formatted)
    
Tab 3: Tri-Engine Verification
    - Multi-image display (columns)
    - Per-image detection status
    - Engine availability indicators
    - Annotated images with color-coded landmarks
    - Detection confidence scores
```

## Error Handling Flow
```
Detection Failures:
    ↓
if no engines detect face:
    ↓
    Vision-Only Mode activated
    ↓
    Geometric scores: all 0.0
    ↓
    Vision analysis continues
    ↓
    LLM informed of Vision-Only mode
    
Partial Detection:
    ↓
if 1-2 engines detect face:
    ↓
    Use available metrics
    ↓
    Confidence score reduced
    ↓
    Display detection summary
    ↓
    Continue with available data
    
API Errors:
    ↓
Stage-aware error handling
    ↓
Return JSON with:
    {
        "error": {
            "stage": "groq_vision|ragie|synthesis",
            "detail": "specific error message"
        }
    }
```

## Data Flow Architecture
```
Input: List[UploadFile]
    ↓
Validation → Decoding → Image Processing
    ↓
Tri-Engine Analysis → Metric Aggregation
    ↓
Vision Analysis → Advice Retrieval
    ↓
Consensus Synthesis → Report Generation
    ↓
Output: JSON Response
    {
        "geometric_scores": {
            "vision_only_mode": bool,
            "tri_engine_confidence": float,
            "detection_summary": [...],
            "eye_symmetry": float,
            "jaw_symmetry": float,
            "golden_ratio_score": float,
            "dlib_vertical_balance": float,
            "left_nasolabial_angle_degrees": float,
            "right_nasolabial_angle_degrees": float,
            "left_e_line_upper_lip_distance": float,
            "right_e_line_upper_lip_distance": float
        },
        "visual_analysis": str,
        "retrieved_advice": str,
        "glowup_plan": str,
        "annotated_image_base64": str,
        "tri_engine_detailed_results": [...]
    }
```

## Clinical Standards Integration
```
Metric Normalization:
    ↓
Eye Symmetry: 1.0 - (asymmetry / max_asymmetry)
    Golden Ratio: 1.0 - |(ratio - 1.618) / 0.5|
    Vertical Balance: 1.0 - |(eyes_to_mouth / face_height - 0.35) / 0.15|
    
Profile Standards:
    ↓
Nasolabial Angle: 90-110° = Ideal
    E-Line Distance: Smaller = Better (closer to ideal)
    E-Line Score: 1.0 / (1.0 + distance_sum)
    
Conflict Resolution:
    ↓
>10% difference = Conflict Flagged
    Take better (higher) score
    Document conflict in report