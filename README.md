# Local Travel Planner

A local-first trip-planning starter built with React, FastAPI, LangChain, and LangGraph. It uses the repository's Ollama model setup by default and can also connect to a local vLLM OpenAI-compatible endpoint. It drafts itineraries from trip details and saved preferences; it does not search live inventory, book travel, or determine visa eligibility.

## Run locally

### 1. Configure Python and the local model

From the repository root, create and activate a virtual environment, then install the backend dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

By default, the backend uses `OLLAMA_BASE_URL=http://localhost:11434` and `OLLAMA_MODEL=qwen2.5-coder:7b`, matching the existing sample. Make sure Ollama is running and that model is available. For better travel-planning responses, point `OLLAMA_MODEL` at a general-purpose instruct model supported by your local Ollama installation.

To use the vLLM OpenAI-compatible server instead, set:

```powershell
$env:TRAVEL_AGENT_MODEL_PROVIDER = "vllm"
$env:TRAVEL_AGENT_MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct-AWQ"
$env:TRAVEL_AGENT_BASE_URL = "http://localhost:8000/v1"
```

The vLLM model name must match the name served by your vLLM instance.

### 2. Enable encrypted local profile storage (optional)

Generate a Fernet encryption key and keep it private:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
$env:TRAVEL_AGENT_ENCRYPTION_KEY = "<paste-the-generated-key>"
```

The encrypted profile is written to `data\traveler-profile.enc` by default. Set `TRAVEL_AGENT_DATA_DIR` to change the local data directory. Back up the key separately if you need to recover the profile; losing it makes the saved data unreadable. Without a key, profile persistence is disabled and the API explains how to enable it. Do not commit the key or profile.

### 3. Start the API and React UI

In one PowerShell terminal:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --app-dir backend --reload
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://127.0.0.1:5173`).

## Privacy and integration boundaries

- The profile stores only the travel fields entered in the form. It is encrypted at rest with the local Fernet key; the key is not stored alongside the profile. Avoid entering details you do not need for planning.
- Trip requests and profile context are sent to the configured model server. With a local Ollama/vLLM server they remain on the configured machine/network; changing the endpoint may send them elsewhere.
- Visa notes are a research checklist, not legal or current entry advice. Confirm rules with the destination government's official immigration site or embassy/consulate for the traveler's citizenship and dates.
- Booking and visa-provider MCP tools are not connected in this starter. Add explicitly configured provider tools behind the planner before enabling live searches or bookings; review each server's permissions and require user confirmation before any purchase.
