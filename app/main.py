from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import numpy as np
import cv2
import base64
import os
import json
import asyncio
import signal
import time
from dotenv import load_dotenv
import groq
from ragie import Ragie
from typing import List, Dict, Any
import tri_engine_analysis
import simple_analysis

# load environment variables from .env file (if present)
load_dotenv()

# Global variables for clients (will be initialized on first use)
_groq_client = None
_ragie_client = None

def get_groq_client():
    """Get or create Groq client with proper environment variable loading."""
    global _groq_client
    if _groq_client is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY environment variable is not set")
        _groq_client = groq.Client(api_key=api_key)
    return _groq_client

def get_ragie_client():
    """Get or create Ragie client with proper environment variable loading."""
    global _ragie_client
    if _ragie_client is None:
        auth_key = os.getenv("RAGIE_API_KEY")
        if not auth_key:
            raise ValueError("RAGIE_API_KEY environment variable is not set")
        _ragie_client = Ragie(auth=auth_key)
    return _ragie_client

app = FastAPI(title="GlowUp AI Backend - Tri-Engine Architecture")


def encode_image_to_base64(data: bytes) -> str:
    """Return base64-encoded string of image bytes without prefix."""
    return base64.b64encode(data).decode("utf-8")


def analyze_images_with_groq(image_bytes_list: List[bytes]) -> str:
    """Send multiple views of the same face to Groq's vision-preview model.

    The model is instructed to identify front/left/right views and provide a
    consensus description of skin texture and bone structure while ignoring
    lighting artifacts.
    """
    prompt_text = (
        "You are an Objective Aesthetic Consultant analyzing multiple angles of the same face. "
        "Identify which image is Front, Left Profile, and Right Profile. "
        "Compare all three views systematically to provide a consensus description of skin texture, "
        "bone structure, and facial features. "
        
        "CRITICAL INSTRUCTIONS: "
        "1. IGNORE any features that appear in only ONE image - these are likely lighting artifacts, "
        "shadows, or temporary conditions (e.g., facial expressions, temporary blemishes). "
        "2. ONLY report features that are CONSISTENT across ALL THREE views. "
        "3. If features differ between views, explicitly state the uncertainty and describe "
        "what you can confirm from the consensus. "
        "4. Focus on permanent structural characteristics, not temporary conditions. "
        "5. Provide a clinical, objective assessment without sugar-coating. "
        
        "For each image, explicitly state which angle it represents, then provide a "
        "consolidated, objective description based on consensus across all views."
    )
    content: List[dict] = [{"type": "text", "text": prompt_text}]
    for b in image_bytes_list:
        b64 = encode_image_to_base64(b)
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
        })

    try:
        groq_client = get_groq_client()
        resp = groq_client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role": "user", "content": content}],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"Error in vision analysis: {str(e)}"


def retrieve_advice_from_ragie(vision_description: str) -> str:
    """Query Ragie for grooming and aesthetic advice and synthesize it."""
    try:
        ragie_client = get_ragie_client()
        result = ragie_client.retrievals.retrieve(
            request={
                "query": f"Grooming and aesthetic advice for {vision_description}",
                "top_k": 8,
            }
        )
        raw_snippets = "\n".join([c.text for c in result.scored_chunks])
        
        # Synthesize raw snippets into something human-readable
        prompt = (
            "You are an Aesthetic Guide. Synthesize the following raw text snippets from clinical dermatology "
            "and aesthetic manuals into a readable, personal summary. Remove all PDF filenames, page numbers, "
            "and technical citation markers (e.g., '[18]', 'PUB2025').\n\n"
            "Raw Snippets:\n" + raw_snippets + "\n\n"
            "Output ONLY a 3-4 paragraph markdown synthesis of the most relevant advice for a person with this face."
        )
        
        groq_client = get_groq_client()
        resp = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"Advice synthesis temporarily unavailable: {str(e)}"


def cross_reference_golden_ratio(tri_metrics: dict, vision_text: str) -> Dict[str, Any]:
    """Cross-reference Golden Ratio analysis between Tri-Engine and Groq Vision"""
    # Extract Golden Ratio score from Tri-Engine
    tri_golden_ratio = tri_metrics.get("golden_ratio_score", 0.0)
    
    # Analyze vision text for Golden Ratio references
    vision_golden_ratio_indicators = []
    
    # Look for Golden Ratio related terms in vision analysis
    vision_lower = vision_text.lower()
    if any(term in vision_lower for term in ["golden ratio", "golden proportion", "1.618", "phi", "divine proportion"]):
        vision_golden_ratio_indicators.append("Direct Golden Ratio mention")
    
    if any(term in vision_lower for term in ["harmonious", "balanced", "proportional", "symmetrical"]):
        vision_golden_ratio_indicators.append("Harmony indicators")
    
    if any(term in vision_lower for term in ["face shape", "facial proportions", "face width", "face height"]):
        vision_golden_ratio_indicators.append("Proportion analysis")
    
    # Determine vision-based Golden Ratio assessment
    vision_golden_ratio_score = 0.0
    if vision_golden_ratio_indicators:
        # If vision mentions Golden Ratio concepts, give it weight
        vision_golden_ratio_score = 0.7  # Base score for mentioning concepts
    
    # Cross-reference analysis
    agreement_level = 0.0
    if tri_golden_ratio > 0 and vision_golden_ratio_score > 0:
        # Both systems detected Golden Ratio elements
        agreement_level = min(tri_golden_ratio, vision_golden_ratio_score)
    elif tri_golden_ratio > 0.8:
        # Tri-Engine shows high Golden Ratio, vision should confirm
        agreement_level = tri_golden_ratio * 0.5
    elif vision_golden_ratio_score > 0.5:
        # Vision detected Golden Ratio concepts, cross-reference with Tri score
        agreement_level = vision_golden_ratio_score * 0.5
    
    return {
        "tri_engine_golden_ratio": tri_golden_ratio,
        "vision_golden_ratio_score": vision_golden_ratio_score,
        "cross_reference_agreement": agreement_level,
        "vision_indicators": vision_golden_ratio_indicators,
        "final_golden_ratio_score": (tri_golden_ratio + agreement_level) / 2
    }

def calculate_general_score(tri_metrics: dict, vision_text: str, cross_ref_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate a general score out of ten based on all available data"""
    # Base components for general score
    components = {}
    
    # 1. Tri-Engine geometric components (40% weight)
    eye_symmetry = tri_metrics.get("eye_symmetry", 0.0)
    jaw_symmetry = tri_metrics.get("jaw_symmetry", 0.0)
    eye_to_face = tri_metrics.get("eye_to_face_ratio", 0.0)
    golden_ratio_tri = tri_metrics.get("golden_ratio_score", 0.0)
    
    # Average geometric score (normalized to 10)
    geometric_avg = (eye_symmetry + jaw_symmetry + eye_to_face + golden_ratio_tri) / 4
    components["geometric_score"] = geometric_avg * 10
    
    # 2. Cross-referenced Golden Ratio (20% weight)
    cross_ref_golden = cross_ref_data.get("final_golden_ratio_score", 0.0)
    components["cross_referenced_golden_ratio"] = cross_ref_golden * 10
    
    # 3. Vision analysis quality (20% weight)
    vision_quality = 0.0
    vision_lower = vision_text.lower()
    
    # Check for comprehensive analysis indicators
    if len(vision_text) > 200:  # Substantial analysis
        vision_quality += 0.3
    if any(term in vision_lower for term in ["bone structure", "facial structure"]):
        vision_quality += 0.2
    if any(term in vision_lower for term in ["skin texture", "complexion"]):
        vision_quality += 0.2
    if any(term in vision_lower for term in ["profile", "angle", "view"]):
        vision_quality += 0.2
    if "symmetry" in vision_lower:
        vision_quality += 0.1
    
    components["vision_analysis_quality"] = vision_quality * 10
    
    # 4. Profile analysis (if available) (20% weight)
    profile_score = 0.0
    if any(key.startswith(('left_', 'right_', 'avg_')) for key in tri_metrics.keys()):
        # Profile metrics available
        nasolabial_avg = tri_metrics.get("avg_nasolabial_angle_degrees", 0)
        e_line_avg = tri_metrics.get("avg_e_line_upper_lip_distance", float('inf'))
        
        if nasolabial_avg:
            # Ideal nasolabial angle is 90-110 degrees
            if 90 <= nasolabial_avg <= 110:
                profile_score += 0.6
            elif 85 <= nasolabial_avg <= 115:
                profile_score += 0.4
            else:
                profile_score += 0.2
        
        if e_line_avg != float('inf') and e_line_avg < 5:  # Good E-line
            profile_score += 0.4
        elif e_line_avg < 10:  # Acceptable E-line
            profile_score += 0.2
    
    components["profile_analysis"] = profile_score * 10
    
    # Calculate weighted general score
    general_score = (
        components["geometric_score"] * 0.4 +
        components["cross_referenced_golden_ratio"] * 0.2 +
        components["vision_analysis_quality"] * 0.2 +
        components["profile_analysis"] * 0.2
    )
    
    # Determine score category
    if general_score >= 8.5:
        category = "Exceptional"
        description = "Outstanding facial harmony and structure"
    elif general_score >= 7.0:
        category = "Excellent"
        description = "Very good proportions with minor areas for enhancement"
    elif general_score >= 5.5:
        category = "Good"
        description = "Pleasant features with room for optimization"
    elif general_score >= 4.0:
        category = "Average"
        description = "Typical proportions with several enhancement opportunities"
    else:
        category = "Below Average"
        description = "Significant opportunities for aesthetic improvement"
    
    return {
        "general_score": round(general_score, 1),
        "category": category,
        "description": description,
        "components": components,
        "max_possible_score": 10.0
    }

def synthesize_glowup_plan(metrics: dict, vision_text: str, ragie_advice: str) -> str:
    """Use Groq LLM to combine inputs into a markdown report as Objective Aesthetic Consultant."""
    # Check if we're in Vision-Only mode - with maximum error handling
    vision_only = False
    try:
        # Ensure metrics is a dictionary and has the key
        if metrics and isinstance(metrics, dict):
            vision_only = bool(metrics.get("vision_only_mode", False))
        else:
            vision_only = False
    except Exception as e:
        # Fallback in case of any key access issues
        vision_only = False
        # Log the error for debugging (this won't show in UI but helps with debugging)
        print(f"Vision-only mode detection error in synthesize_glowup_plan: {e}")
        print(f"metrics type: {type(metrics)}")
        print(f"metrics content: {metrics}")
    
    # Cross-reference Golden Ratio analysis
    cross_ref_data = cross_reference_golden_ratio(metrics, vision_text)
    
    # Calculate general score out of ten
    general_score_data = calculate_general_score(metrics, vision_text, cross_ref_data)
    
    if vision_only:
        prompt = (
            "You are an Objective Aesthetic Consultant. Based on the following vision analysis data, "
            "create a structured markdown report for a personalized 'Glow-Up Plan'.\n\n"
            "IMPORTANT: This analysis is Vision-Only mode - no geometric metrics are available.\n\n"
            "Visual Analysis (Groq Vision):\n" + vision_text + "\n\n"
            "Retrieved Advice (Ragie snippets):\n" + ragie_advice + "\n\n"
            "CRITICAL REQUIREMENTS:\n"
            "1. Provide 100% objective, clinical assessment without sugar-coating\n"
            "2. Use clinical terminology (e.g., 'mandibular recession', 'infraorbital hollowness')\n"
            "3. Focus on permanent structural characteristics, not temporary conditions\n"
            "4. If features differ between views, explicitly state uncertainty\n"
            "5. Do not make assumptions - only report consensus findings\n\n"
            "STRUCTURE REQUIREMENTS:\n"
            "1. Start with 'Strengths' section highlighting any positive features\n"
            "2. Follow with 'Opportunities' section for areas of improvement\n"
            "3. Use clinical, objective language throughout\n"
            "4. Provide specific, actionable recommendations\n"
            "5. Reference multi-view consensus data when available\n\n"
            "Output a markdown-formatted report with sections like: Summary, Strengths, Opportunities, Recommendations, Action Plan."
        )
    else:
        prompt = (
            "You are an Objective Aesthetic Consultant. Based on the following multi-view consensus data, "
            "create a structured markdown report for a personalized 'Glow-Up Plan'.\n\n"
            "GENERAL SCORE: {general_score}/10 ({category})\n"
            "DESCRIPTION: {description}\n\n"
            "CROSS-REFERENCED GOLDEN RATIO ANALYSIS:\n"
            "- Tri-Engine Golden Ratio Score: {tri_golden:.2f}/1.0\n"
            "- Vision Analysis Golden Ratio Score: {vision_golden:.2f}/1.0\n"
            "- Cross-Reference Agreement: {agreement:.2f}/1.0\n"
            "- Final Golden Ratio Score: {final_golden:.2f}/1.0\n\n"
            "Geometric Scores (Tri-Engine metrics):\n" + str(metrics) + "\n\n"
            "Visual Analysis (Groq Vision):\n" + vision_text + "\n\n"
            "Retrieved Advice (Ragie snippets):\n" + ragie_advice + "\n\n"
            "CRITICAL REQUIREMENTS:\n"
            "1. Use consensus of all 3 angles to provide 100% objective, clinical report\n"
            "2. If data is contradictory, explicitly state the uncertainty\n"
            "3. Provide clinical terminology (e.g., 'mandibular recession', 'infraorbital hollowness')\n"
            "4. Focus on permanent structural characteristics, not temporary conditions\n"
            "5. Ignore features appearing in only one image (likely lighting artifacts)\n"
            "6. CRITICAL: Cross-reference Golden Ratio analysis between Tri-Engine metrics and Vision analysis\n"
            "7. Report the General Score of {general_score}/10 and explain what contributes to this score\n\n"
            "STRUCTURE REQUIREMENTS:\n"
            "1. Start with 'Strengths' section highlighting high-scoring metrics (Halo features)\n"
            "2. Follow with 'Opportunities' section for lower-scoring areas\n"
            "3. Explicitly reference profile data (E-line, nasolabial angles) when making recommendations\n"
            "4. Use clinical, objective language throughout\n"
            "5. Provide specific, actionable recommendations\n"
            "6. Reference multi-view consensus data when available\n"
            "7. Include Golden Ratio cross-reference analysis\n"
            "8. Reference the General Score and explain its components\n\n"
            "Output a markdown-formatted report with sections like: Summary, Strengths, Opportunities, Golden Ratio Analysis, Recommendations, Action Plan."
        ).format(
            general_score=general_score_data["general_score"],
            category=general_score_data["category"],
            description=general_score_data["description"],
            tri_golden=cross_ref_data["tri_engine_golden_ratio"],
            vision_golden=cross_ref_data["vision_golden_ratio_score"],
            agreement=cross_ref_data["cross_reference_agreement"],
            final_golden=cross_ref_data["final_golden_ratio_score"]
        )
    
    try:
        groq_client = get_groq_client()
        resp = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"Error in glow-up plan synthesis: {str(e)}"


def synthesize_mass_appeal(metrics: dict, vision_text: str) -> dict:
    """Analyze demographics and general appeal based on facial features."""
    prompt = (
        "You are a Mass Appeal Specialist & Facial Profiler. Based on the following facial analysis data, "
        "provide a structured assessment of the user's public appeal.\n\n"
        "Geometric Metrics:\n" + str(metrics) + "\n\n"
        "Visual Description:\n" + vision_text + "\n\n"
        "TASKS:\n"
        "1. Identify 3-4 target demographics where this facial structure typically has the highest appeal.\n"
        "2. Rate 'General Public Appeal' on a scale of 1-10 with justification.\n"
        "3. Provide a 'Social Perception' (how others likely perceive the user's personality based on facial traits).\n"
        "4. Provide a 'Broad Facial Archetype' name and description (e.g., 'The Architect', 'The Romantic', 'The Vanguard').\n\n"
        "Output as JSON with keys: 'target_demographics' (list), 'public_appeal_score' (int), 'public_appeal_justification' (str), 'social_perception' (str), 'archetype_name' (str), 'archetype_description' (str)."
    )
    
    try:
        groq_client = get_groq_client()
        resp = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(resp.choices[0].message.content)
    except Exception as e:
        return {"error": f"Mass appeal analysis failed: {str(e)}"}


def normalize_score(raw_value: float, ideal_value: float = 1.0, max_deviation: float = 0.5) -> float:
    """Normalize raw metric values to a 0-1 scale where 1.0 is ideal."""
    if raw_value <= ideal_value:
        return max(0.0, min(1.0, raw_value / ideal_value))
    else:
        return max(0.0, min(1.0, 1.0 - (raw_value - ideal_value) / max_deviation))


def resolve_conflicts(mediapipe_metrics: dict, dlib_metrics: dict) -> dict:
    """Resolve conflicts between MediaPipe and Dlib metrics."""
    resolved = {}
    
    # Eye symmetry conflict resolution
    mp_eye = mediapipe_metrics.get("eye_symmetry", 0)
    dl_eye = dlib_metrics.get("dlib_eye_symmetry", 0)
    
    if abs(mp_eye - dl_eye) > 0.1:  # >10% difference
        resolved["eye_symmetry_conflict"] = True
        resolved["eye_symmetry"] = max(mp_eye, dl_eye)  # Take the better (higher) score
    else:
        resolved["eye_symmetry_conflict"] = False
        resolved["eye_symmetry"] = (mp_eye + dl_eye) / 2
    
    # Golden ratio conflict resolution
    mp_golden = mediapipe_metrics.get("golden_ratio_score", 0)
    dl_golden = dlib_metrics.get("dlib_golden_ratio", 0)
    
    if abs(mp_golden - dl_golden) > 0.1:
        resolved["golden_ratio_conflict"] = True
        resolved["golden_ratio_score"] = max(mp_golden, dl_golden)
    else:
        resolved["golden_ratio_conflict"] = False
        resolved["golden_ratio_score"] = (mp_golden + dl_golden) / 2

    # Jaw symmetry resolution
    mp_jaw = mediapipe_metrics.get("jaw_symmetry", 0)
    dl_jaw = dlib_metrics.get("dlib_jaw_symmetry", 0)
    resolved["jaw_symmetry"] = (mp_jaw + dl_jaw) / 2 if (mp_jaw and dl_jaw) else (mp_jaw or dl_jaw)

    # Eye to face ratio (MediaPipe primary)
    resolved["eye_to_face_ratio"] = mediapipe_metrics.get("eye_to_face_ratio", 0)
    
    return resolved


def build_tri_engine_metric_map(per_view_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate Tri-Engine metrics across all views."""
    frontal_metrics = []
    left_profile = None
    right_profile = None
    detection_summary = []

    for result in per_view_results:
        view = result.get("view_classification", "unknown")
        mediapipe_metrics = result.get("mediapipe_metrics", {})
        dlib_metrics = result.get("dlib_metrics", {})
        profile_metrics = result.get("profile_metrics", {})
        confidence = result.get("detection_confidence", 0.0)
        
        detection_summary.append({
            "view": view,
            "confidence": confidence,
            "has_mediapipe": result.get("mediapipe_landmarks") is not None,
            "has_dlib": result.get("dlib_landmarks") is not None
        })
        
        if view == "front":
            # Resolve conflicts between engines for frontal view
            resolved = resolve_conflicts(mediapipe_metrics, dlib_metrics)
            frontal_metrics.append(resolved)
        elif view == "left_profile" and profile_metrics:
            left_profile = profile_metrics
        elif view == "right_profile" and profile_metrics:
            right_profile = profile_metrics

    # Aggregate frontal metrics
    aggregated_frontal = {}
    if frontal_metrics:
        keys = frontal_metrics[0].keys()
        for key in keys:
            values = [m[key] for m in frontal_metrics if key in m and isinstance(m[key], (int, float))]
            if values:
                aggregated_frontal[key] = float(np.mean(values))

    return {
        "frontal_analysis": aggregated_frontal or {},
        "left_profile": left_profile or {},
        "right_profile": right_profile or {},
        "detection_summary": detection_summary,
        "tri_engine_confidence": float(np.mean([d["confidence"] for d in detection_summary])) if detection_summary else 0.0
    }


@app.post("/analyze")
async def analyze_images(files: List[UploadFile] = File(...)):
    """Analyze multiple views using Tri-Engine Architecture (MediaPipe, Dlib, DeepFace)."""
    if not files or len(files) < 3:
        raise HTTPException(
            status_code=400,
            detail="At least 3 images are required: Front, Left Profile, Right Profile.",
        )

    current_stage = "validation"

    try:
        images: List[np.ndarray] = []
        raw_bytes_list: List[bytes] = []

        # Basic validation and decoding for each uploaded file
        for file in files:
            if not file.content_type.startswith("image/"):
                raise HTTPException(status_code=400, detail="All files must be images.")

            contents = await file.read()
            raw_bytes_list.append(contents)
            nparr = np.frombuffer(contents, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                raise HTTPException(status_code=400, detail="One of the images could not be decoded.")
            images.append(img)

        current_stage = "tri_engine_analysis"
        
        # Initialize Tri-Engine analyzer
        analyzer = tri_engine_analysis.get_tri_engine_analyzer()
        
        # Analyze each image with Tri-Engine
        per_view_results = []
        # Map file indices to view types based on upload order
        view_labels = ["front", "left_profile", "right_profile"]
        
        for idx, img in enumerate(images):
            result = analyzer.analyze_image(img)
            result["index"] = idx
            # Assign view type based on upload order (Front, Left Profile, Right Profile)
            if idx < len(view_labels):
                result["view_classification"] = view_labels[idx]
            else:
                result["view_classification"] = "additional_front"
            per_view_results.append(result)

        # Check for successful detection
        successful_detections = [r for r in per_view_results if r["detection_confidence"] > 0.4]
        
        if not successful_detections:
            # Vision-Only mode
            geometric_scores = {
                "vision_only_mode": True,
                "note": "No geometric metrics available - using vision analysis only",
                "tri_engine_confidence": 0.0,
                "frontal_analysis": {
                    "eye_symmetry": 0.0,
                    "jaw_symmetry": 0.0,
                    "golden_ratio_score": 0.0,
                    "vertical_balance": 0.0
                }
            }
        else:
            # Build comprehensive Tri-Engine metric map
            metric_map = build_tri_engine_metric_map(per_view_results)
            
            # Normalize and structure metrics for frontend
            geometric_scores = {
                "vision_only_mode": False,
                "tri_engine_confidence": metric_map["tri_engine_confidence"],
                "detection_summary": metric_map["detection_summary"]
            }
            
            # Add normalized frontal metrics
            frontal = metric_map.get("frontal_analysis") or {}
            for key, value in frontal.items():
                if isinstance(value, (int, float)):
                    geometric_scores[key] = float(value)
            
            # Add profile metrics with normalization
            left_profile = metric_map.get("left_profile") or {}
            right_profile = metric_map.get("right_profile") or {}
            
            for key, value in left_profile.items():
                if isinstance(value, (int, float)):
                    geometric_scores[f"left_{key}"] = float(value)
            
            for key, value in right_profile.items():
                if isinstance(value, (int, float)):
                    geometric_scores[f"right_{key}"] = float(value)
            
            # Add aggregated profile metrics
            if left_profile and right_profile:
                for key in left_profile:
                    if key in right_profile and isinstance(left_profile[key], (int, float)) and isinstance(right_profile[key], (int, float)):
                        avg_value = (left_profile[key] + right_profile[key]) / 2
                        geometric_scores[f"avg_{key}"] = float(avg_value)

        current_stage = "groq_vision"
        try:
            description = analyze_images_with_groq(raw_bytes_list)
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "stage": "groq_vision",
                        "detail": str(e),
                    }
                },
            )

        current_stage = "ragie"
        try:
            advice = retrieve_advice_from_ragie(description)
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "stage": "ragie",
                        "detail": str(e),
                    }
                },
            )

        current_stage = "synthesis"
        try:
            glowup_plan = synthesize_glowup_plan(geometric_scores, description, advice)
        except Exception as e:
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "stage": "synthesis",
                        "detail": str(e),
                    }
                },
            )

        current_stage = "annotation"
        # Generate Tri-Engine annotated images for all successfully detected images
        annotated_images = []
        for result in per_view_results:
            if result["detection_confidence"] > 0.4 and result["annotated_image"] is not None:
                annotated_img = result["annotated_image"]
                _, buffer = cv2.imencode(".png", annotated_img)
                img_b64 = base64.b64encode(buffer).decode("utf-8")
                annotated_images.append({
                    "index": result["index"],
                    "view": result.get("view_classification", f"Image {result['index'] + 1}"),
                    "annotated_image_base64": img_b64,
                    "detection_confidence": result["detection_confidence"],
                    "has_mediapipe": result.get("mediapipe_landmarks") is not None,
                    "has_dlib": result.get("dlib_landmarks") is not None
                })
        
        # Return the first annotation for backward compatibility, plus all annotations
        annotated_base64 = annotated_images[0]["annotated_image_base64"] if annotated_images else ""
        all_annotated_images = annotated_images

        # Prepare a serializable version of detailed results for the frontend if needed
        # We only keep the metadata and remove the raw numpy arrays
        serializable_detailed = []
        for r in per_view_results:
            serializable_detailed.append({
                "index": r.get("index"),
                "view": r.get("view_classification"),
                "confidence": r.get("detection_confidence"),
                "has_mediapipe": r.get("mediapipe_landmarks") is not None,
                "has_dlib": r.get("dlib_landmarks") is not None,
                "basic_metrics": {**r.get("mediapipe_metrics", {}), **r.get("dlib_metrics", {}), **r.get("profile_metrics", {})}
            })

        # Update geometric_scores with the serializable mapping for the frontend carousel
        geometric_scores["global_metric_map"] = {"per_image": serializable_detailed}

        # FINAL STEP: Mass Appeal Analysis
        current_stage = "mass_appeal"
        mass_appeal_data = synthesize_mass_appeal(geometric_scores, description)

        return JSONResponse(
            content={
                "geometric_scores": geometric_scores,
                "visual_analysis": description,
                "retrieved_advice": advice,
                "glowup_plan": glowup_plan,
                "annotated_image_base64": annotated_base64,
                "all_annotated_images": all_annotated_images,
                "mass_appeal": mass_appeal_data
            }
        )

    except HTTPException:
        # Re-raise FastAPI HTTPExceptions directly
        raise
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "stage": current_stage,
                    "detail": str(e),
                }
            },
        )