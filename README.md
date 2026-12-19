# Argo Ocean Explorer

Argo Ocean Explorer is an Android ocean-data dashboard that combines interactive maps, analytics, Argo profile data, and an AI-powered chatbot. The app is built with Kotlin and Jetpack Compose and communicates with a FastAPI backend that serves data, streaming responses, and chat functionality.

## Features

- Explore ARGO float locations on an interactive map
- Filter observations by region, date, coordinates, and depth
- View profile and time-series analytics
- Stream large Arrow datasets to the Android app
- Ask ocean-data questions through a chatbot interface
- Inspect summaries and forecast-style analytics

## Architecture

```text
Android app (Jetpack Compose)
        |
        | REST / streaming HTTP
        v
FastAPI backend (main.py)
        |
        +-- PostgreSQL (observation/query data)
        +-- ChromaDB (retrieval data)
        +-- Argopy (ARGO data access)
        +-- Ollama (local language model)
```

## Repository Structure

```text
app/src/main/java/com/example/argooceanexplorer/
  data/       Models, API clients, repositories, paging, and Arrow parsing
  ui/         Compose screens and reusable UI components
  viewmodel/  Map state and application UI state
app/src/main/res/ Android resources
main.py       FastAPI API server and data ingestion endpoints
agents.py     Query classification and analysis agents
gradle/       Gradle version catalog and wrapper
```

## Android App Setup

### Requirements

- Android Studio (latest stable release recommended)
- JDK 11
- Android SDK 26 or newer on a device/emulator
- Android Studio SDK Platform 36
- A running FastAPI backend

### Run

1. Open the repository in Android Studio.
2. Let Gradle synchronize and download dependencies.
3. Start the backend on the same network as the Android device/emulator.
4. Update the base URL in `app/src/main/java/com/example/argooceanexplorer/data/network/RetrofitClient.kt`:
   - Android emulator: `http://10.0.2.2:8000/`
   - Physical device: `http://<your-computer-LAN-IP>:8000/`
5. Run the `app` configuration from Android Studio.

## Backend Setup

The backend requires Python, PostgreSQL, Ollama, and supporting ARGO/vector database services.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The backend uses the following environment-independent defaults:

- API port: `8000`
- Time zone: `Asia/Kolkata`
- Chroma collection: `argo_db`
- Chroma data folder: `chroma_db`
- Ollama model: `qwen2.5:1.5B`

Install the Ollama model used by the application before starting the chatbot:

```bash
ollama pull qwen2.5:1.5B
```

Configure the PostgreSQL, ChromaDB, and any other local service integrations required by `main.py` and `agents.py` before running the backend. The repository also expects local Python modules named `chroma` and `session`; make sure those modules or their implementations are present in the deployment environment.

## API Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | API health/root response |
| `POST` | `/session` | Create a chatbot session |
| `GET` | `/session/{sid}` | Retrieve a chatbot session |
| `GET` | `/argo-data-stream` | Stream filtered ARGO data as Arrow data |
| `GET` | `/map_data` | Retrieve observations for map and filter views |
| `GET` | `/chatbot` | Ask a question about ARGO ocean data |
| `GET` | `/fetch-now` | Trigger a data fetch |
| `GET` | `/fetch-status` | Check data-fetch status |

## Tests

Run the Android unit tests:

```bash
./gradlew test
```

Run instrumentation tests on an emulator or connected device:

```bash
./gradlew connectedAndroidTest
```

## Notes

- `RetrofitClient` currently contains a network-specific base IP; update it for each development environment.
- FastAPI CORS is currently open to all origins and should be restricted for production.
- The backend depends on local databases and AI services, so external credentials and service configuration must be supplied by the deployment environment.
