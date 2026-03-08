# GlowUp AI

An objective facial analysis application that provides geometric measurements, visual assessments, and personalized grooming advice using AI.

## Features

- **Geometric Analysis**: MediaPipe facial landmark detection for symmetry and ratio calculations
- **Visual Assessment**: Groq Vision analysis for clinical skin, bone structure, and grooming evaluation
- **Personalized Advice**: Ragie-powered retrieval of relevant grooming and aesthetic recommendations
- **AI Synthesis**: Groq LLM integration for structured "Glow-Up" plans
- **Visual Verification**: Annotated images showing detected facial landmarks
- **Web Interface**: Streamlit frontend with tabbed results display

## Setup

### Prerequisites

- Python 3.12+
- API keys for Groq and Ragie

### Installation

1. Clone or download the project files
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Create a `.env` file in the project root with your API keys:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   RAGIE_API_KEY=your_ragie_api_key_here
   ```

### Running the Application

1. Start the FastAPI backend:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

2. In a separate terminal, start the Streamlit frontend:
   ```bash
   streamlit run app/frontend.py --server.port 8501 --server.address 127.0.0.1
   ```

3. Open your browser to `http://127.0.0.1:8501` to use the application

## Usage

1. **Upload & Analyze**: Select a clear facial photo (JPG/PNG format)
2. **Results**: View geometric scores, visual analysis, retrieved advice, and the synthesized glow-up plan
3. **Annotated Image**: See the facial landmarks detected by MediaPipe for verification

## Architecture

- **Backend** (`app/main.py`): FastAPI server handling image uploads and AI integrations
- **Analysis** (`app/analysis.py`): MediaPipe landmark detection and metric calculations
- **Frontend** (`app/frontend.py`): Streamlit web interface
- **Environment** (`.env`): API key configuration

## API Endpoints

- `POST /analyze`: Accepts image files and returns comprehensive facial analysis

## Dependencies

- FastAPI: Web framework
- MediaPipe: Facial landmark detection
- Groq: Vision and LLM services
- Ragie: Document retrieval and advice
- Streamlit: Web interface
- OpenCV: Image processing
- NumPy: Numerical computations

## Notes

- The application downloads the MediaPipe face landmark model on first use
- All AI services require valid API keys
- Results are generated objectively without sugar-coating
- The system provides fallback messages if AI services are unavailable