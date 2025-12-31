# SyngogTegn_AI

This is application code using Streamlit and FastAPI backend for generating videos from children's drawings using prompt enhancement and video generation models.

## Project Structure

```
SyngogTegn_AI/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── endpoints.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── prompt_enhancer.py
│   │   └── video_generator.py
│   |── models/
│   |   ├── __init__.py
│   |   └── schemas.py
|   ├── prompts/
|   │   └── prompts.py
|   ├── utils/
|   │   ├── __init__.py
|   │   └── helper.py
├── frontend/
│   └── app.py
├── logs/
│   └── app.log
|── .env
├── README.md
└── requirements.txt
```

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/krunal-nexuslink/Nexuslink-VideoGenDemo.git
   ```

2. Go inside the /SyngogTegn_AI directory and install dependencies:
   ```bash
   cd SyngogTegn_AI
   
   # Make sure to have python>=3.10, if not then install it
   sudo apt update
   sudo apt install python3.12 python3.12-venv python3.12-dev


   # Create  a virtual environment and activate it.
   python3.12 -m venv .venv
   source ../.venv/bin/activate

   # Install dependencies in it.
   pip install -r requirements.txt

   # Install ffmpeg for upscaling the resolution
   sudo apt update
   sudo apt install ffmpeg
   ```

<!-- 3. Install Ollama and download the qwen2.5 Model
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   
   ollama serve &
   
   ollama pull qwen2.5vl:7b
   ``` -->

4. Set your environment variables in a `.env` file (e.g., `REPLICATE_API_TOKEN`).

5. Run the Backend server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --reload
   ```
6. Run the Frontend:
   ```bash
   cd frontend

   streamlit run app.py
   ```

   **Note: Make sure you set the port and other variables in `.env` file correctly.**

## API Endpoints

- `POST /generate-video` — Enhance prompt and generate video.

## Logging

The backend uses Python's `logging` library for info and error logs.
