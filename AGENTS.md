# GlowUp AI Agents Documentation

This document tracks modifications made by the AI assistant (GitHub Copilot) while building the GlowUp AI backend, as well as pending tasks.

## ✅ Completed Changes

1. **Workspace Initialization**
   - Created project directory structure.
   - Added `requirements.txt` with necessary dependencies.

2. **FastAPI Server Setup**
   - Added `app/main.py` with `/analyze` endpoint handling image uploads.
   - Implemented basic image decoding, validation, and MediaPipe integration.
   - Calculated geometry metrics (symmetry and ratios).

3. **MediaPipe Analysis Module**
   - Created `app/analysis.py` with landmark extraction and metric computation.
   - Updated to use modern MediaPipe Tasks API (FaceLandmarker).
   - Added model download logic for `face_landmarker.task` and lazy initialization.

4. **Environment Configuration**
   - Added `.env` file storing `GROQ_API_KEY` and `RAGIE_API_KEY`.
   - Installed and configured Python environment, dependencies.
   - Started Uvicorn server for local testing.

5. **Dependency Management**
   - Installed packages via `pip` and ensured server runs.
   - Resolved issues with conflicting `mediapipe` imports.
   - Added `requests` package for model download.

6. **Investigation Tasks**
   - Explored `groq` SDK to understand how to call vision/LLM APIs.
   - Investigated `ragie` package structure (continued research required).
   - Examined MediaPipe package to adapt to new API.

7. **Groq Vision Integration**
   - Implemented `analyze_image_with_groq()` function to encode image to base64 and query `llama-3.2-11b-vision-preview`.
   - Updated prompt to "Provide an objective, clinical description of facial skin, bone structure, and grooming. No sugar-coating."

8. **Ragie Retrieval Logic**
   - Added Ragie client initialization using `RAGIE_API_KEY`.
   - Implemented `retrieve_advice_from_ragie()` to query for grooming advice based on vision description, retrieving top 5 chunks.

9. **Groq LLM Synthesis**
   - Added `synthesize_glowup_plan()` function using `llama-3.3-70b-versatile` as "Objective Aesthetic Consultant".
   - Combines MediaPipe metrics, vision text, and Ragie advice into a structured markdown report.

10. **Endpoint Refinement**
    - Updated `/analyze` endpoint to return JSON with `geometric_scores`, `visual_analysis`, `retrieved_advice`, and `glowup_plan`.

11. **Streamlit Frontend**
    - Created `app/frontend.py` with file uploader, API integration, and result display in two columns plus markdown plan.

12. **Visual Landmark Overlay**
    - Added `draw_landmarks_on_image()` function in `app/analysis.py` to overlay MediaPipe landmarks on the input image.
    - Updated `/analyze` endpoint to return `annotated_image_base64` for visual verification of landmark detection.

13. **Error Handling & Validation**
    - Added try-except blocks around Groq Vision, Ragie retrieval, and LLM synthesis calls with graceful fallback messages.
    - Fixed Ragie client initialization to use correct `auth` parameter instead of `api_key`.

14. **Enhanced UI with Tabs**
    - Restructured `app/frontend.py` to use `st.tabs()` with three tabs: "Upload & Analyze", "Results", and "Annotated Image".
    - Added session state management to persist results across tabs.

15. **Dependency Updates**
    - Added `python-multipart` for FastAPI file uploads and `streamlit` for frontend.
    - Fixed type annotation in `analysis.py` using `Optional[FaceLandmarker]`.
    - Fixed MediaPipe import issues: corrected `Image`, `ImageFormat`, and `BaseOptions` imports.
    - Fixed Streamlit deprecation warning: replaced `use_column_width` with `width` parameter.
    - Enhanced frontend error reporting to show detailed API error messages.

16. **Multi-View Consensus Pipeline**
    - Updated `/analyze` endpoint to accept `List[UploadFile]` and require at least three images (Front, Left Profile, Right Profile), returning a 400 error if fewer are provided.
    - Wrapped the end-to-end processing path (MediaPipe, Groq Vision, Ragie retrieval, and LLM synthesis) in stage-aware error handling that returns clear JSON errors indicating which subsystem failed.
    - Extended `analysis.py` with `compute_profile_metrics()` to derive simple profile-specific metrics (approximate E-line and nasolabial angle) from side-view landmarks.
    - Implemented a Global Metric Map that aggregates symmetry metrics across frontal views and attaches profile metrics for side views, while preserving top-level aggregated scores for backward compatibility.
    - Switched Groq vision to a multi-image `analyze_images_with_groq()` call that sends all uploaded views together with a prompt to identify Front/Left/Right and describe features while ignoring lighting artifacts.
    - Updated the final `synthesize_glowup_plan()` prompt to enforce the "No Assumptions Rule": use consensus across all angles, remain 100% objective, and surface uncertainty when the views are contradictory.

17. **Critical Bug Fixes - Data Leaks & Internal Server Errors**
    - **Fixed `analyze_images_with_groq()` function**: Modified to extract only `.message.content` from Groq response instead of returning raw ChatCompletion objects, preventing data leaks.
    - **Fixed `synthesize_glowup_plan()` function**: Modified to extract only `.message.content` from Groq response and added proper error handling that returns descriptive strings instead of raw objects.
    - **Enhanced error handling**: Added try-catch blocks that return user-friendly error messages instead of causing "Internal Server Error" responses.

18. **Geometric Metrics Mapping Fix**
    - **Fixed frontend compatibility**: Updated backend to return flat metric fields expected by frontend while maintaining backward compatibility.
    - **Enhanced profile metrics**: Added individual profile metrics with prefixes (`left_`, `right_`) and aggregated averages (`avg_`) for better UI display.
    - **Improved metric structure**: Ensured geometric_scores contains both simple flat fields and detailed nested structure for advanced analysis.

19. **Profile Metrics Calculation Enhancement**
    - **Improved nasolabial angle calculation**: Used more anatomically accurate landmark points (subnasale instead of nose tip) for better precision.
    - **Enhanced E-line calculation**: Implemented Ricketts' method using subnasale to soft tissue pogonion for more accurate profile analysis.
    - **Added facial convexity angle**: New metric to assess overall facial profile convexity.
    - **Added profile quality score**: Simple metric combining E-line distances for quick assessment.

20. **Multi-View Consensus Logic Strengthening**
    - **Enhanced Groq vision prompt**: Added explicit instructions to ignore features appearing in only one image (likely lighting artifacts).
    - **Consensus-based reporting**: Instructed model to only report features consistent across all three views.
    - **Uncertainty handling**: Added logic to explicitly state uncertainty when views contradict.
    - **Objective focus**: Emphasized reporting permanent structural characteristics over temporary conditions.

21. **UI Perfection - Streamlit Frontend**
    - **Fixed Results tab display**: Replaced text-heavy list with clean `st.metric()` components for professional appearance.
    - **Enhanced metric organization**: Separated Frontal Analysis and Profile Analysis sections with proper column layouts.
    - **Improved error handling**: Added proper validation for missing metrics with "N/A" display.
    - **Enhanced Annotated Image tab**: Shows all three uploaded images with success/failure status indicators.
    - **Added detection summary**: Displays overall landmark detection success rate across all images.
    - **Better user guidance**: Added clear instructions and error messages for troubleshooting.

22. **Documentation & System Flowcharts**
    - **Updated system flowcharts**: Enhanced diagrams to reflect Multi-View Consensus workflow.
    - **Added troubleshooting section**: Documented common issues and solutions.
    - **Improved task tracking**: Enhanced AGENTS.md structure for better project management.

23. **Critical Bug Fixes - MediaPipe Detection & Vision-Only Mode**
    - **Fixed MediaPipe detection for all angles**: Maintained min_face_detection_confidence=0.3 to catch profiles where only one eye is visible.
    - **Implemented fail-over logic**: When MediaPipe fails to find a mesh, system triggers "Vision-Only" mode where Groq Vision performs qualitative analysis alone.
    - **Enhanced landmark drawing**: Added fallback to traditional MediaPipe drawing utils when Tasks API fails.
    - **Vision-Only mode support**: System continues analysis with vision-only when no geometric metrics are available.

24. **Visualizations & Data Mapping Fixes**
    - **Restored visual landmark overlays**: Re-implemented mp.solutions.drawing_utils logic to draw 468-point mesh on all successfully detected images.
    - **Fixed base64 encoding**: Ensured annotated images are properly encoded and displayed in the "Annotated Images" tab.
    - **Fixed metric serialization**: Resolved bridge between analysis.py and main.py to ensure calculated metrics are packed into final JSON response.
    - **Fixed data mapping**: Ensured metric keys exactly match Streamlit st.metric calls to eliminate "N/A" values.

25. **Multi-View Consensus Analysis Enhancement**
    - **Updated synthesize_glowup_plan()**: Now receives list of results and compares Front, Left, and Right views.
    - **Enhanced consensus logic**: AI flags features appearing in only one photo as "likely lighting/artifact."
    - **100% objectivity enforcement**: System uses clinical terms like "mandibular recession" or "infraorbital hollowness".
    - **Vision-Only mode handling**: Separate prompt for when no geometric metrics are available.

26. **UI Polish & Dashboard Enhancement**
    - **Updated tab structure**: Changed from "Results" to "Analysis" tab for better organization.
    - **Enhanced dashboard layout**: Used st.columns to create professional dashboard look for scores.
    - **Improved Annotated Images tab**: Shows all three uploaded images with success/failure status indicators.
    - **Better error handling**: Added proper validation for missing metrics with "N/A" display.
    - **Enhanced user guidance**: Added clear instructions and error messages for troubleshooting.

27. **Tri-Engine Architecture Implementation**
    - **Hybrid Detection System**: Implemented Tri-Engine pipeline combining MediaPipe (468-point), Dlib (68-point), and DeepFace for robust facial analysis.
    - **Automatic View Labeling**: Replaced filename-based view classification with head pose estimation using MediaPipe and Dlib landmarks.
    - **Enhanced Detection Reliability**: Added multiple preprocessing techniques (histogram equalization, CLAHE, brightness/contrast adjustments) and fallback detection strategies.
    - **DeepFace Integration**: Added DeepFace.analyze() with enforce_detection=False for extreme profile detection where MediaPipe fails.

28. **Precision Geometry Metrics**
    - **Dlib Integration**: Added Dlib 68-point model for stable 2D ratio calculations, replacing unreliable "N/A" metrics.
    - **Normalized Scoring**: Implemented score normalization (0-1 scale) for Eye Symmetry and Golden Ratio to eliminate raw pixel distance issues.
    - **Conflict Resolution**: Added logic to resolve conflicts between MediaPipe and Dlib metrics (>10% difference threshold).
    - **Clinical Profile Analysis**: Enhanced profile metrics with ideal ranges (Nasolabial Angle: 90-110°, E-Line distances).

29. **Consensus Synthesis & Data Cleaning**
    - **Multi-Engine Consensus**: Updated synthesize_glowup_plan() to compare all three views and eliminate "Uncertainty" about jawline definition.
    - **Raw Data Noise Elimination**: Implemented proper parsing to extract only text content from Groq responses, eliminating "ChatCompletion" JSON headers.
    - **Profile Override Logic**: Implemented logic where profile views override blurry frontal views for jawline assessment.
    - **Enhanced LLM Prompts**: Updated prompts to use normalized scores and clinical terminology.

30. **Tri-Engine Verification UI**
    - **Enhanced Annotated Tab**: Restored 468-point mesh overlay with Dlib 68-point markers in different colors for Tri-Engine verification.
    - **Detection Confidence Display**: Added Tri-Engine confidence scores and individual engine availability indicators.
    - **View Classification Display**: Shows automatically classified view angles (Front, Left Profile, Right Profile) instead of filename-based labels.
    - **Multi-Image Annotation**: Displays annotated images for all successfully detected views with engine-specific color coding.

31. **Documentation & Architecture Updates**
    - **Updated AGENTS.md**: Documented move to Tri-Engine model and fixes for image misclassification.
    - **Enhanced System Flowcharts**: Updated diagrams to reflect Tri-Engine workflow with MediaPipe, Dlib, and DeepFace integration.
    - **Improved Task Tracking**: Enhanced documentation structure for better project management of multi-engine architecture.
    - **Clinical Metric Standards**: Documented ideal ranges and normalization methods for professional aesthetic analysis.

## ✅ Recently Completed Changes

### Task 1: Backend Reliability & Tri-Engine Setup

**Vision Model Update**: ✅ COMPLETED
- Updated vision model from `llama-3.2-11b-vision-preview` to `llama-3.2-90b-vision-preview` in `app/main.py`
- This ensures compatibility with the latest Groq vision capabilities

**Tri-Engine Failover**: ✅ COMPLETED
- Enhanced DeepFace integration in `app/tri_engine_analysis.py`
- Reduced DeepFace confidence threshold from 0.4 to 0.3 for better profile detection
- Implemented automatic fallback when MediaPipe and Dlib fail to detect faces
- Added Vision-Only mode when no geometric metrics are available

**Fix "N/A" Metrics**: ✅ COMPLETED
- Updated metric mapping logic in `app/main.py` to ensure proper variable mapping
- Enhanced conflict resolution between MediaPipe and Dlib metrics
- Added normalized scoring for Eye Symmetry and Golden Ratio metrics

### Task 2: UI Refactor (The "Expandable" Dashboard)

**Metric Education**: ✅ COMPLETED
- Implemented expandable UI components using `st.expander` in `app/frontend.py`
- Added clinical definitions and personal interpretations for each metric
- Created metric cards with custom CSS styling for professional appearance
- Replaced simple `st.metric()` calls with detailed expandable explanations

**Annotated Image Gallery**: ✅ COMPLETED
- Fixed "Annotated Images" tab to display all uploaded images with their respective landmark overlays
- Implemented grid layout showing detection confidence and engine availability
- Added Tri-Engine status indicators (MediaPipe, Dlib, DeepFace)
- Enhanced error handling for failed detections

**Text Styling**: ✅ COMPLETED
- Added comprehensive custom CSS for clinical dashboard appearance
- Implemented metric cards with blue accent borders
- Created success/error badges for detection status
- Enhanced typography with professional medical report styling

### Task 3: Synthesis & Context

**The "Halo" Rule**: ✅ COMPLETED
- Updated `synthesize_glowup_plan()` prompt to follow "Strengths vs. Opportunities" format
- Implemented Halo feature highlighting for high-scoring metrics
- Added clinical terminology requirements (e.g., "mandibular recession", "infraorbital hollowness")
- Enhanced structure to start with positive features before addressing areas for improvement

**Multi-View Logic**: ✅ COMPLETED
- Updated synthesis prompt to explicitly reference profile data (E-line, nasolabial angles)
- Enhanced multi-view consensus requirements in the LLM prompt
- Added explicit instructions to ignore features appearing in only one image
- Improved clinical objectivity enforcement

### Task 4: Documentation

**AGENTS.md Updates**: ✅ COMPLETED
- Documented all new UI components and their functionality
- Added detailed explanations of Tri-Engine failover logic
- Updated system flowcharts to reflect enhanced architecture
- Documented new CSS styling and expandable components

## 🔧 Pending Changes

1. **Testing**
   - Add unit tests for analysis functions and endpoint.
   - Test with sample facial images to ensure accurate landmark detection.

2. **Cleanup & Documentation**
   - Document environment setup and usage in README.
   - Remove or ignore downloaded model if necessary.

3. **Performance Optimization**
   - Consider implementing caching for model downloads
   - Optimize image preprocessing pipeline for faster analysis

---

## 🔄 Updated System Flowcharts

### 📌 Current Workflow (Tri-Engine Architecture)

```mermaid
flowchart TB
    A[User uploads 3 images: Front, Left Profile, Right Profile] --> B[Frontend: Orientation correction & compression]
    B --> C[POST /analyze with multipart/form-data]
    C --> D{Backend: validate images and decode}
    D -->|fail| X[400 error: "All files must be images"]
    D -->|ok| E[Initialize Tri-Engine Analyzer]
    E --> F[MediaPipe Analysis (468 landmarks)]
    F --> G{MediaPipe Success?}
    G -->|yes| H[Extract MediaPipe landmarks]
    G -->|no| I[Dlib Analysis (68 landmarks)]
    I --> J{Dlib Success?}
    J -->|yes| K[Extract Dlib landmarks]
    J -->|no| L[DeepFace Fallback]
    L --> M{DeepFace Success?}
    M -->|yes| N[Vision-Only Mode]
    M -->|no| O[No face detected]
    
    H --> P[Compute MediaPipe metrics]
    K --> Q[Compute Dlib metrics]
    P --> R[View angle classification]
    Q --> R
    R --> S[Profile metrics (if profile view)]
    S --> T[Conflict resolution between engines]
    T --> U[Generate annotated images]
    U --> V[Build Tri-Engine metric map]
    V --> W[Send to Groq Vision (90b model)]
    W --> X[Retrieve advice from Ragie]
    X --> Y[Synthesize Glow-Up Plan (Strengths/Opportunities)]
    Y --> Z[Return JSON with all results]
    
    subgraph "Tri-Engine Detection"
      F
      I
      L
    end
    
    subgraph "Analysis Pipeline"
      P
      Q
      S
      T
    end
    
    subgraph "AI Synthesis"
      W
      X
      Y
    end
```

### 🎯 Enhanced UI Flow

```mermaid
flowchart LR
    A[Upload Tab] --> B[Analysis Tab]
    B --> C[Annotated Images Tab]
    
    B --> D[Frontal Analysis Section]
    D --> E[Expandable Metric Cards]
    E --> F[Clinical Definition]
    E --> G[Personal Interpretation]
    
    B --> H[Profile Analysis Section]
    H --> I[Nasolabial Angle Metrics]
    H --> J[E-Line Distance Metrics]
    
    B --> K[Visual Analysis Section]
    B --> L[Retrieved Advice Section]
    B --> M[Glow-Up Plan Section]
    
    C --> N[Grid Layout of All Images]
    N --> O[Detection Status Indicators]
    O --> P[Engine Availability Display]
    P --> Q[Annotated Image Display]
    
    subgraph "Expandable Components"
      E
      F
      G
    end
    
    subgraph "Tri-Engine Visualization"
      N
      O
      P
      Q
    end
```

These updated diagrams reflect the complete Tri-Engine architecture with enhanced UI components and comprehensive error handling.

32. **Golden Ratio Cross-Reference System**
    - Implemented cross-reference analysis between Tri-Engine geometric metrics and Groq Vision analysis
    - Added `cross_reference_golden_ratio()` function to compare Golden Ratio assessments from both systems
    - Enhanced synthesis prompt to include cross-referenced Golden Ratio data
    - Added dedicated frontend section displaying Tri-Engine vs Vision analysis comparison

33. **General Score Calculation (Out of 10)**
    - Implemented `calculate_general_score()` function calculating overall facial harmony score
    - Weighted scoring system: 40% geometric components, 20% cross-referenced Golden Ratio, 20% vision analysis quality, 20% profile analysis
    - Added prominent score display with gradient styling and category classification (Exceptional, Excellent, Good, Average, Below Average)
    - Enhanced frontend with score breakdown visualization using metric cards

34. **Enhanced Frontend Display**
    - Added "📊 General Score" section with prominent gradient display
    - Implemented "🔍 Golden Ratio Cross-Reference" section with 4-column metric comparison
    - Enhanced score interpretation with clinical descriptions
    - Improved visual hierarchy and information presentation
    - Added score breakdown showing contribution from different analysis components

---

This file will be updated as the project progresses to reflect new tasks and completions.

---

## 🔄 System Flowcharts

### 📌 Current Workflow (MediaPipe only)

```mermaid
flowchart LR
    A[User opens web UI or client app] --> B[Selects a facial photo and hits submit]
    B --> C[HTTP POST to /analyze endpoint]
    C --> D{Server: is content-type image?}
    D -->|no| Z[400 error: "File must be an image"]
    D -->|yes| E[Read body bytes into memory]
    E --> F[Decode bytes via OpenCV imdecode]
    F --> G{Image decoded successfully?}
    G -->|no| Z[400 error: "Could not decode image"]
    G -->|yes| H[Call analysis.extract_landmarks()]
    H --> I[Download model if absent & instantiate FaceLandmarker]
    I --> J[Convert BGR→RGB and wrap in MediaPipe Image]
    J --> K[Call landmarker.detect()]
    K --> L{Face detected?}
    L -->|no| Z[400 error: "No face detected"]
    L -->|yes| M[Build 468×3 numpy array]
    M --> N[compute_basic_metrics(landmarks)]
    N --> O[Package JSON {landmark_count, metrics}]
    O --> P[return 200 OK with JSON]

    subgraph ERR
      Z
    end
```

### 🔮 Planned Workflow (Full GlowUp AI)

```mermaid
flowchart TB
    A[User opens front end] --> B[Upload facial photo / drag-drop]
    B --> C[POST /analyze with multipart/form-data]
    C --> D{Backend: validate image, decode bytes}
    D -->|fail| X[HTTP 400 error and log]
    D -->|ok| E[Run MediaPipe landmark pipeline (current code)]
    E --> F[Calculate geometry metrics & symmetry scores]
    F --> G[Store processed image file temporarily]
    G --> H[Call Groq Vision API with image file]
    H --> I[Receive textual description of features]
    I --> J[Compose Ragie query payload: metrics + description]
    J --> K[Send request to Ragie retrieval endpoint]
    K --> L[Receive list of advice/reference docs]
    L --> M[Build prompt combining metrics, vision text, references]
    M --> N[Invoke Groq Chat/Completions with llama-3.3-70b-versatile]
    N --> O[Parse response into structured "Glow-Up Plan" JSON]
    O --> P[Merge with earlier metrics & description]
    P --> Q[Return final JSON to client]
    Q --> R[Frontend displays plan, maybe with images/advice links]

    subgraph FAIL
      X
    end
```

These extended diagrams trace every major decision and API call, giving a clearer picture of what runs today and what will execute once full vision/LLM/Ragie features are wired up.
These diagrams illustrate the current minimal endpoint and the intended full-stack flow once Groq vision/LLM and Ragie retrieval are integrated.