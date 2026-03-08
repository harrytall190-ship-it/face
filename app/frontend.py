import streamlit as st
import requests
import io
import base64
import cv2
import numpy as np
from PIL import Image

# Custom CSS for clinical dashboard styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        border-left: 4px solid #007bff;
        padding: 10px;
        border-radius: 5px;
        margin-bottom: 10px;
    }
    .metric-header {
        font-size: 16px;
        font-weight: bold;
        color: #333;
        margin-bottom: 5px;
    }
    .metric-value {
        font-size: 18px;
        font-weight: bold;
        color: #007bff;
    }
    .expander-header {
        font-weight: bold;
        color: #007bff;
    }
    .clinical-definition {
        font-size: 14px;
        color: #666;
        margin-bottom: 10px;
        padding: 10px;
        background-color: #f0f8ff;
        border-radius: 5px;
    }
    .personal-interpretation {
        font-size: 14px;
        color: #333;
        padding: 10px;
        background-color: #fff;
        border-radius: 5px;
        border: 1px solid #e0e0e0;
    }
    .report-section {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }
    .success-badge {
        background-color: #d4edda;
        color: #155724;
        padding: 5px 10px;
        border-radius: 15px;
        font-size: 12px;
        font-weight: bold;
    }
    .error-badge {
        background-color: #f8d7da;
        color: #721c24;
        padding: 5px 10px;
        border-radius: 15px;
        font-size: 12px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown("<h1 style='text-align: center; color: #007bff;'>GlowUp AI: Clinical Aesthetic Analysis</h1>", unsafe_allow_html=True)

# Initialize session state
if 'results' not in st.session_state:
    st.session_state.results = None

def correct_image_orientation(image_bytes):
    """Detect and correct image orientation using EXIF data and face detection"""
    try:
        # Open image with PIL to check EXIF data
        pil_image = Image.open(io.BytesIO(image_bytes))
        
        # Try to get EXIF orientation
        try:
            exif = pil_image._getexif()
            if exif is not None:
                orientation = exif.get(274)  # EXIF orientation tag
                if orientation == 3:
                    pil_image = pil_image.rotate(180, expand=True)
                elif orientation == 6:
                    pil_image = pil_image.rotate(270, expand=True)
                elif orientation == 8:
                    pil_image = pil_image.rotate(90, expand=True)
        except:
            pass  # No EXIF data or error reading it
        
        # Convert to OpenCV format for face detection
        open_cv_image = np.array(pil_image)
        # Convert RGB to BGR
        open_cv_image = open_cv_image[:, :, ::-1].copy()
        
        # Try to detect face to ensure it's upright
        try:
            import cv2
            gray = cv2.cvtColor(open_cv_image, cv2.COLOR_BGR2GRAY)
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            faces = face_cascade.detectMultiScale(gray, 1.1, 5)
            
            if len(faces) == 0:
                # Try rotating image to find face
                rotations = [90, 180, 270]
                for angle in rotations:
                    rotated = cv2.rotate(open_cv_image, cv2.ROTATE_90_CLOCKWISE if angle == 90 else 
                                                       cv2.ROTATE_180 if angle == 180 else 
                                                       cv2.ROTATE_90_COUNTERCLOCKWISE)
                    gray_rotated = cv2.cvtColor(rotated, cv2.COLOR_BGR2GRAY)
                    faces_rotated = face_cascade.detectMultiScale(gray_rotated, 1.1, 5)
                    
                    if len(faces_rotated) > 0:
                        open_cv_image = rotated
                        break
        
        except Exception as e:
            # If face detection fails, just use the EXIF-corrected image
            pass
        
        # Convert back to bytes
        pil_corrected = Image.fromarray(open_cv_image[:, :, ::-1])  # Convert BGR back to RGB
        buffer = io.BytesIO()
        pil_corrected.save(buffer, format='JPEG')
        return buffer.getvalue()
        
    except Exception as e:
        # If anything fails, return original bytes
        return image_bytes
        
def compress_image(image_bytes, max_size=(1024, 1024), quality=80):
    """Resize and compress image to reduce payload size."""
    try:
        img = Image.open(io.BytesIO(image_bytes))
        # Convert to RGB if necessary (e.g. for PNG/RGBA)
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
        
        # Resize maintaining aspect ratio
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=quality, optimize=True)
        return buffer.getvalue()
    except Exception as e:
        st.warning(f"Compression failed: {e}. Using original image.")
        return image_bytes

# Tabs
tab1, tab2, tab3, tab4 = st.tabs(["Upload & Analyze", "Analysis", "Annotated Images", "Mass Appeal"])

with tab1:
    st.header("Upload & Analyze")
    st.write("Upload images for each facial angle. Each upload will be automatically labeled.")
    
    # Separate upload buttons for each angle
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.subheader("📸 Front View")
        front_image = st.file_uploader("Upload Front View", type=["jpg", "jpeg", "png"], key="front")
        if front_image:
            st.image(front_image, caption="Front View", width=200)
    
    with col2:
        st.subheader("📸 Left Profile")
        left_profile_image = st.file_uploader("Upload Left Profile", type=["jpg", "jpeg", "png"], key="left_profile")
        if left_profile_image:
            st.image(left_profile_image, caption="Left Profile", width=200)
    
    with col3:
        st.subheader("📸 Right Profile")
        right_profile_image = st.file_uploader("Upload Right Profile", type=["jpg", "jpeg", "png"], key="right_profile")
        if right_profile_image:
            st.image(right_profile_image, caption="Right Profile", width=200)

    # Check if all required images are uploaded
    files_ready = all([front_image, left_profile_image, right_profile_image])

    if st.button("Analyze with Tri-Engine", disabled=not files_ready):
        if not files_ready:
            st.warning("Please upload all three images: Front View, Left Profile, and Right Profile.")
        else:
            # Correct orientation and compress images before sending to backend
            def process_image(img_file):
                # 1. Correct orientation
                processed_bytes = correct_image_orientation(img_file.getvalue())
                # 2. Compress to speed up network and processing
                processed_bytes = compress_image(processed_bytes)
                return processed_bytes

            front_bytes = process_image(front_image)
            left_bytes = process_image(left_profile_image)
            right_bytes = process_image(right_profile_image)
            
            # Prepare multipart form-data with labeled files
            multipart_files = [
                ("files", ("front_view.jpg", front_bytes, "image/jpeg")),
                ("files", ("left_profile.jpg", left_bytes, "image/jpeg")),
                ("files", ("right_profile.jpg", right_bytes, "image/jpeg"))
            ]
            
            with st.spinner("Running Tri-Engine Analysis (MediaPipe + Dlib + DeepFace)..."):
                response = None
                try:
                    # Increased timeout to 180 seconds for deep analysis
                    response = requests.post("http://127.0.0.1:8001/analyze", files=multipart_files, timeout=180)
                    
                    if response.status_code == 200:
                        st.session_state.results = response.json()
                        st.success("Tri-Engine Analysis Complete!")
                        st.balloons()
                    else:
                        # Try to show structured JSON error if available
                        try:
                            error_json = response.json()
                            # Extract detail if it's a standard FastAPI/custom error dict
                            if isinstance(error_json, dict):
                                if "detail" in error_json:
                                    error_detail = error_json["detail"]
                                elif "error" in error_json and "detail" in error_json["error"]:
                                    error_detail = error_json["error"]["detail"]
                                else:
                                    error_detail = str(error_json)
                            else:
                                error_detail = str(error_json)
                        except Exception:
                            error_detail = response.text if response.text else f"HTTP {response.status_code}"
                        st.error(f"Analysis failed: {error_detail}")
                
                except requests.exceptions.Timeout:
                    st.error("Analysis timed out after 180 seconds. Tri-Engine analysis (MediaPipe + Dlib + DeepFace + Groq Vision) is computationally intensive. Please try again with smaller images or check the backend status.")
                except requests.exceptions.ConnectionError:
                    st.error("Unable to connect to the analysis server. Please ensure the FastAPI server is running on http://127.0.0.1:8000")
                except Exception as e:
                    st.error(f"Network error during analysis: {str(e)}. Please try again.")

with tab2:
    st.header("Results")
    if st.session_state.results:
        data = st.session_state.results
        gs = data.get("geometric_scores") or {}
        
        # General Score Section (New)
        st.subheader("📊 General Score")
        
        # Extract general score from glowup plan if available
        glowup_plan = data.get("glowup_plan", "")
        general_score = None
        category = None
        description = None
        
        if glowup_plan:
            # Parse the general score from the glowup plan
            lines = glowup_plan.split('\n')
            for line in lines:
                if "GENERAL SCORE:" in line:
                    try:
                        # Extract score from format: "GENERAL SCORE: 7.2/10 (Excellent)"
                        score_part = line.split("GENERAL SCORE:")[1].strip()
                        score_str = score_part.split('/')[0]
                        general_score = float(score_str)
                        category_part = score_part.split('(')[1].split(')')[0]
                        category = category_part
                        break
                    except:
                        pass
        
        if general_score is not None and category is not None:
            # Create a large, prominent score display
            st.markdown(f"""
            <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 15px; text-align: center; color: white; box-shadow: 0 4px 6px rgba(0,0,0,0.1);'>
                <h2 style='margin: 0; font-size: 48px; font-weight: bold;'>{general_score}/10</h2>
                <p style='margin: 10px 0 0 0; font-size: 24px; opacity: 0.9;'>{category}</p>
                <p style='margin: 5px 0 0 0; font-size: 16px; opacity: 0.8;'>{description}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Score breakdown
            st.markdown("### Score Breakdown")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Geometric Harmony", f"{gs.get('eye_symmetry', 0) + gs.get('jaw_symmetry', 0) + gs.get('eye_to_face_ratio', 0) + gs.get('golden_ratio_score', 0):.1f}/4.0", 
                         delta=None, help="Symmetry and proportion analysis")
            
            with col2:
                st.metric("Golden Ratio", f"{gs.get('golden_ratio_score', 0):.1f}/1.0", 
                         delta=None, help="Facial proportion harmony")
            
            with col3:
                st.metric("Vision Analysis", "Quality Score", 
                         delta=None, help="Comprehensive feature analysis")
            
            with col4:
                st.metric("Profile Analysis", "Available" if any(key.startswith(('left_', 'right_', 'avg_')) for key in gs.keys()) else "N/A", 
                         delta=None, help="Side view assessment")
        else:
            st.info("General score will be calculated and displayed after analysis completion.")
        
        st.markdown("---")
        
        # Check if we're in Vision-Only mode - with maximum error handling
        vision_only_mode = False  # Default to False
        try:
            # Ensure gs is a dictionary
            if gs and isinstance(gs, dict):
                # Safe access to vision_only_mode key
                vision_only_mode = bool(gs.get("vision_only_mode", False))
            else:
                # If gs is None, empty, or not a dict, default to False
                vision_only_mode = False
        except Exception as e:
            # Maximum fallback - if anything goes wrong, default to False
            vision_only_mode = False
            # Log the error for debugging (this won't show in UI but helps with debugging)
            print(f"Vision-only mode detection error: {e}")
            print(f"gs type: {type(gs)}")
            print(f"gs content: {gs}")
        
        if vision_only_mode:
            st.info("""
            **Vision-Only Analysis Mode**
            
            No facial landmarks were detected in the uploaded images, so geometric metrics are not available. 
            The analysis continues using only AI vision analysis of your facial features.
            
            **What this means:**
            - No symmetry or proportion measurements
            - No Golden Ratio calculations  
            - Analysis based solely on visual feature assessment
            - Recommendations will be more general rather than metric-specific
            """)
        else:
            # Frontal Metrics Section
            st.subheader("Frontal Analysis")
            
            # Define metric definitions and interpretations
            def get_metric_info(metric_name, value):
                definitions = {
                    "eye_symmetry": {
                        "definition": "Measures the balanced alignment of the eyes relative to the facial midline.",
                        "interpretation": f"Score: {value:.2f}/1.00. Your symmetry is {'Excellent' if value > 0.9 else 'Good' if value > 0.8 else 'Fair' if value > 0.7 else 'Low'}. Higher is better."
                    },
                    "jaw_symmetry": {
                        "definition": "Measures the balance between the left and right sides of the mandible (jawline).",
                        "interpretation": f"Score: {value:.2f}/1.00. {'Highly Symmetrical' if value > 0.9 else 'Slightly Asymmetrical' if value > 0.7 else 'Noticeably Asymmetrical'}. Higher is better."
                    },
                    "golden_ratio_score": {
                        "definition": "Measures facial proportion harmony compared to the mathematical 'Golden Ratio' (1.618:1).",
                        "interpretation": f"Harmony Level: {value:.2f}/1.00. Values closer to 1.0 indicate highly harmonic proportions. Your score indicates {'High Harmony' if value > 0.85 else 'Moderate Harmony' if value > 0.7 else 'Unique Proportions'}."
                    },
                    "eye_to_face_ratio": {
                        "definition": "The vertical positioning of the eye line relative to total face height (Ideal ~0.3-0.4).",
                        "interpretation": f"Position Score: {value:.2f}/1.00. This assesses if your eyes are positioned at an aesthetically balanced height. Your score is {'Excellent' if value > 0.9 else 'Good'}."
                    }
                }
                return definitions.get(metric_name, {"definition": "Metric definition not available.", "interpretation": "Interpretation not available."})
            
            # Create metric cards with expandable explanations
            metrics_data = [
                ("eye_symmetry", "Eye Symmetry", gs.get("eye_symmetry")),
                ("jaw_symmetry", "Jaw Symmetry", gs.get("jaw_symmetry")),
                ("golden_ratio_score", "Golden Ratio Score", gs.get("golden_ratio_score")),
                ("eye_to_face_ratio", "Eye to Face Ratio", gs.get("eye_to_face_ratio"))
            ]
            
            for metric_key, display_name, value in metrics_data:
                if value is not None:
                    # Create metric card
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-header">{display_name}</div>
                        <div class="metric-value">{value:.2f} <small style="font-size: 0.5em; color: #888;">/ 1.0</small></div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Expandable explanation
                    with st.expander(f"Learn more about {display_name}", expanded=False):
                        info = get_metric_info(metric_key, value)
                        st.markdown(f"**Clinical Definition:** {info['definition']}")
                        st.markdown(f"**Personal Interpretation:** {info['interpretation']}")
                else:
                    st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-header">{display_name}</div>
                        <div class="metric-value">N/A</div>
                    </div>
                    """, unsafe_allow_html=True)
                    with st.expander(f"Learn more about {display_name}", expanded=False):
                        st.markdown("**Clinical Definition:** Metric not available due to detection issues.")
                        st.markdown("**Personal Interpretation:** Unable to calculate due to insufficient landmark detection. This may occur with profile views or low-quality images.")

        # Golden Ratio Cross-Reference Analysis (New Section)
        st.subheader("🔍 Golden Ratio Cross-Reference")
        
        # Extract Golden Ratio cross-reference data from glowup plan
        glowup_plan = data.get("glowup_plan", "")
        tri_golden = gs.get("golden_ratio_score", 0)
        vision_golden = 0.0
        agreement = 0.0
        final_golden = 0.0
        
        if glowup_plan:
            lines = glowup_plan.split('\n')
            for line in lines:
                if "Tri-Engine Golden Ratio Score:" in line:
                    try:
                        vision_golden = float(line.split(':')[1].split('/')[0].strip())
                    except:
                        pass
                elif "Vision Analysis Golden Ratio Score:" in line:
                    try:
                        vision_golden = float(line.split(':')[1].split('/')[0].strip())
                    except:
                        pass
                elif "Cross-Reference Agreement:" in line:
                    try:
                        agreement = float(line.split(':')[1].split('/')[0].strip())
                    except:
                        pass
                elif "Final Golden Ratio Score:" in line:
                    try:
                        final_golden = float(line.split(':')[1].split('/')[0].strip())
                    except:
                        pass
        
        # Display cross-reference analysis
        col_gr1, col_gr2, col_gr3, col_gr4 = st.columns(4)
        
        with col_gr1:
            st.metric("Tri-Engine Analysis", f"{tri_golden:.2f}/1.0", 
                     delta=None, help="Geometric proportion analysis from facial landmarks")
        
        with col_gr2:
            st.metric("Vision Analysis", f"{vision_golden:.2f}/1.0", 
                     delta=None, help="Golden Ratio assessment from AI vision analysis")
        
        with col_gr3:
            st.metric("Cross-Reference", f"{agreement:.2f}/1.0", 
                     delta=None, help="Agreement between Tri-Engine and Vision analysis")
        
        with col_gr4:
            st.metric("Final Score", f"{final_golden:.2f}/1.0", 
                     delta=None, help="Combined Golden Ratio assessment")
        
        # Golden Ratio interpretation
        if final_golden > 0.8:
            interpretation = "Excellent Golden Ratio harmony - your facial proportions align closely with ideal mathematical ratios."
        elif final_golden > 0.6:
            interpretation = "Good Golden Ratio harmony - your proportions are well-balanced with minor deviations."
        elif final_golden > 0.4:
            interpretation = "Moderate Golden Ratio harmony - some proportions align with ideal ratios."
        else:
            interpretation = "Unique proportions - your facial structure has distinctive characteristics."
        
        st.info(f"**Golden Ratio Assessment:** {interpretation}")
        
        st.markdown("---")
        
        # Profile Metrics Section (if available)
        if any(key.startswith(('left_', 'right_', 'avg_')) for key in gs.keys()):
            st.subheader("Profile Analysis")
            col3, col4 = st.columns(2)
            
            with col3:
                # Nasolabial Angle
                left_naso = gs.get("left_nasolabial_angle_degrees")
                right_naso = gs.get("right_nasolabial_angle_degrees")
                avg_naso = gs.get("avg_nasolabial_angle_degrees")
                
                if avg_naso is not None:
                    st.metric("Avg Nasolabial Angle", f"{avg_naso:.1f}°", delta=None)
                elif left_naso is not None:
                    st.metric("Left Nasolabial Angle", f"{left_naso:.1f}°", delta=None)
                elif right_naso is not None:
                    st.metric("Right Nasolabial Angle", f"{right_naso:.1f}°", delta=None)
                else:
                    st.metric("Nasolabial Angle", "N/A", delta=None)
            
            with col4:
                # E-Line Status
                left_e_upper = gs.get("left_e_line_upper_lip_distance")
                right_e_upper = gs.get("right_e_line_upper_lip_distance")
                avg_e_upper = gs.get("avg_e_line_upper_lip_distance")
                
                if avg_e_upper is not None:
                    st.metric("Avg E-Line Upper Lip", f"{avg_e_upper:.1f}px", delta=None)
                elif left_e_upper is not None:
                    st.metric("Left E-Line Upper Lip", f"{left_e_upper:.1f}px", delta=None)
                elif right_e_upper is not None:
                    st.metric("Right E-Line Upper Lip", f"{right_e_upper:.1f}px", delta=None)
                else:
                    st.metric("E-Line Upper Lip", "N/A", delta=None)

        # Visual Analysis Section
        st.subheader("Visual Analysis")
        visual_analysis = data.get("visual_analysis", "")
        if visual_analysis:
            # Show a cleaner broad description if available, otherwise fallback
            st.markdown(visual_analysis)
        else:
            st.warning("No visual analysis available")

        # Retrieved Advice Section
        st.subheader("Clinical Aesthetic Guidelines")
        advice = data.get("retrieved_advice", "")
        if advice:
            with st.expander("Show Synthesized Clinical Guidance", expanded=True):
                st.markdown(advice)
        else:
            st.info("No specific guidelines retrieved for these features.")

        # Full Glow-Up Plan Section
        st.subheader("Glow-Up Plan")
        glowup_plan = data.get("glowup_plan", "")
        if glowup_plan:
            st.markdown(glowup_plan)
        else:
            st.warning("No glow-up plan generated")
    else:
        st.write("Upload images and analyze to see results here.")

with tab3:
    st.header("Annotated Images")
    if st.session_state.results:
        data = st.session_state.results
        
        # Check if we have all annotated images from the new backend
        all_annotated_images = data.get("all_annotated_images", [])
        
        if all_annotated_images:
            st.subheader("Tri-Engine Landmark Detection Results")
            
            # Display detection summary first
            successful_images = [img for img in all_annotated_images if img.get("detection_confidence", 0) > 0.4]
            st.write(f"**Detection Summary:** {len(successful_images)}/{len(all_annotated_images)} images successfully analyzed")
            
            # Create a grid layout for all images
            cols = st.columns(len(all_annotated_images))
            
            for idx, img_data in enumerate(all_annotated_images):
                with cols[idx]:
                    view = img_data.get("view", f"Image {idx + 1}")
                    confidence = img_data.get("detection_confidence", 0)
                    has_mediapipe = img_data.get("has_mediapipe", False)
                    has_dlib = img_data.get("has_dlib", False)
                    
                    # Display status badge
                    if confidence > 0.4:
                        st.markdown(f'<span class="success-badge">✅ {view.title()}</span>', unsafe_allow_html=True)
                        st.write(f"**Confidence:** {confidence:.2f}")
                        
                        # Show engine availability
                        engines = []
                        if has_mediapipe:
                            engines.append("MediaPipe (468 pts)")
                        if has_dlib:
                            engines.append("Dlib (68 pts)")
                        
                        if engines:
                            st.write(f"**Engines:** {', '.join(engines)}")
                        else:
                            st.write("**Engines:** DeepFace (Vision-Only)")
                        
                        # Display annotated image
                        img_b64 = img_data.get("annotated_image_base64", "")
                        if img_b64:
                            img_bytes = base64.b64decode(img_b64)
                            st.image(img_bytes, caption=f"{view.title()} - Tri-Engine Landmarks", width=250)
                        else:
                            st.info("Annotation not available")
                    else:
                        st.markdown(f'<span class="error-badge">❌ {view.title()}</span>', unsafe_allow_html=True)
                        st.write("No face detected - landmarks not available")
                        st.info("Ensure this image shows a clear view of the face")
            
            # Add Detailed Landmark Reference
            st.markdown("---")
            st.subheader("📍 Detailed Landmark Reference")
            st.write("Below are the significant landmarks highlighted in the images above. Use this guide to understand your facial detection mapping.")
            
            # Landmark data for the table
            landmark_table = [
                {"Feature": "🔴 Nose Tip", "Description": "Point 1. Used for facial midline and depth calculations.", "Significance": "Primary anchor for symmetry."},
                {"Feature": "🔵 Eye Corners", "Description": "Points 33 (L) & 263 (R). Measures eye width and horizontal alignment.", "Significance": "Key for interocular ratio."},
                {"Feature": "🟡 Chin", "Description": "Point 152. Lowest point of the mandible.", "Significance": "Determines facial height and jaw angle."},
                {"Feature": "🟣 Mouth Corners", "Description": "Points 61 (L) & 291 (R). Measures mouth width and smile symmetry.", "Significance": "Aesthetic balance indicator."},
                {"Feature": "🟢 Jaw Corners", "Description": "Points 234 & 454. Widest points of the mandible.", "Significance": "Defines jawline width and masculinity/femininity index."}
            ]
            
            st.table(landmark_table)

            # Add Point Explorer Interactivity
            st.markdown("---")
            st.subheader("🔍 Interactive Point Explorer")
            selected_point = st.selectbox("Select a landmark to highlight:", 
                                         ["None", "Nose Tip", "Chin", "Left Eye", "Right Eye", "Left Mouth", "Right Mouth"])
            
            if selected_point != "None":
                point_info = next((item for item in landmark_table if selected_point.lower() in item["Feature"].lower()), None)
                if point_info:
                    st.info(f"**{selected_point}:** {point_info['Description']}\n\n**Aesthetic Impact:** {point_info['Significance']}")
                
                # Highlight in images logic (Optional: could show a cropped zoom if we had coordinates)
                st.write(f"Look for the large circle on the images above to locate the {selected_point}.")

            # Add detailed explanation
            with st.expander("Understanding Tri-Engine Detection & Interactivity", expanded=True):
                st.markdown("""
                ### How to interpret your results:
                1. **Look for the Colored Dots**: The large colored dots on your images represent 'Aesthetic Anchor Points'. 
                2. **Hover over values**: In the Analysis tab, hover over interpretation text for deeper clinical context.
                3. **Engine Highlights**: 
                   * **MediaPipe (Small Green dots):** 468 points - captures every micro-contour of your skin and muscle.
                   * **Dlib (Small blue dots):** 68 points - focused on the structural bone geometry.
                
                If any image shows ❌, please re-upload with better lighting. Profiles (Left/Right) are most sensitive to shadows across the nose bridge.
                """)
        else:
            # Fallback to single image annotation (legacy format)
            img_b64 = data.get("annotated_image_base64") or ""
            if img_b64:
                st.subheader("Annotated Image")
                img_data = base64.b64decode(img_b64)
                st.image(img_data, caption="Annotated Image with Landmarks", width=400)
            else:
                st.info("No annotated images available. This may occur if no faces were detected in the uploaded images.")
    else:
        st.write("Upload images and analyze to see annotated images here.")

with tab4:
    st.header("Mass Appeal & Social Perception")
    if st.session_state.results:
        ma = st.session_state.results.get("mass_appeal", {})
        if "error" in ma:
            st.error(ma["error"])
        else:
            # Top Section: Appeal Score
            score = ma.get("public_appeal_score", 0)
            st.markdown(f"""
            <div style='background-color: rgba(255, 255, 255, 0.05); padding: 20px; border-radius: 10px; text-align: center;'>
                <h2 style='margin: 0;'>General Public Appeal</h2>
                <div style='font-size: 48px; font-weight: bold; color: #ff4b4b;'>{score}/10</div>
                <p style='color: #888;'>{ma.get("public_appeal_justification")}</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("---")
            
            col_ma1, col_ma2 = st.columns(2)
            
            with col_ma1:
                st.subheader("🎯 Primary Demographics")
                for demo in ma.get("target_demographics", []):
                    st.markdown(f"- **{demo}**")
                
                st.subheader("🎭 Social Perception")
                st.info(ma.get("social_perception", "No data available."))
            
            with col_ma2:
                st.subheader("🏛️ Facial Archetype")
                arch_name = ma.get("archetype_name", "Unknown Archetype")
                st.markdown(f"### {arch_name}")
                st.write(ma.get("archetype_description", "No description available."))
            
            # Broad Description Section
            st.markdown("---")
            st.subheader("🖼️ Broad Aesthetic Description")
            vision_desc = st.session_state.results.get("visual_analysis", "")
            if vision_desc:
                st.write("Based on multi-view imaging and archetype profiling:")
                st.markdown(vision_desc)
            else:
                st.info("Archetype profiling requires successful vision analysis.")
    else:
        st.write("Upload and analyze images to unlock Mass Appeal insights.")
