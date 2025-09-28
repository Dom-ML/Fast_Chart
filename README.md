# FastChart
Convert natural language straight into flowcharts — with privacy from local models and best-in-class results from OpenAI.

## What it does
Converts text into flowcharts in seconds and gives you **raw Mermaid code** plus a **PNG**.
1. **Input Processing** – Your natural language description is processed by the selected model  
2. **Chart Generation** – The AI produces Mermaid syntax from your description  
3. **Validation** – A built-in validator checks Mermaid syntax guidelines  
4. **Rendering** – Charts render to PNG via `mermaid-cli`  
5. **File Management** – Charts are saved with timestamps and descriptions

**Example Input:**
```
"Wake up if it's sunny outside, drink water in the garden. Otherwise, stay inside and use a bright light. 
Then, make coffee if it's a workout day. Half an hour of deep work if it's a workout day, after that. If it's not 
a workout day, one hour of deep work. So, if it's a workout day after that half hour of deep work I'm going to do 
the workout, and then after the workout or the one hour of deep work, I'm going to have breakfast. "
```

**Generated Output:**
```mermaid
flowchart TD
    A[Wake up] --> B{Sunny outside?}
    B -- Yes --> C[Drink water in the garden]
    B -- No --> D[Stay inside and use a bright light]
    C --> E{Workout day?}
    D --> E
    E -- Yes --> F[Make coffee]
    E -- No --> G[One hour of deep work]
    F --> H[Half hour of deep work]
    H --> I[Do workout]
    G --> J[One hour of deep work]
    I --> K[Have breakfast]
    J --> K
```

### Running local LLMs 

Using LM Studio, which can mimic the OpenAI API for local models. Find instructions here for installation: https://lmstudio.ai/docs/app#how-do-i-install-lm-studio

Tested this with these models running locally using LM Studio:
- **qwen3-14b 4bit** - Supports thinking tokens for advanced reasoning
- **qwen3-4b-2507 4bit** - Non-thinking model, faster performance

Both perform well, but GPT-4.1-nano provides slightly better labels for the sections on the flow charts.

## Setup


### Setup Python env

```bash
conda create -n FastChart python=3.10.18
conda activate FastChart
pip install mermaid-cli gradio langchain-openai python-dotenv langchain-core langgraph fastapi uvicorn
```
### Running models from OpenAI and tracing with LangSmith (optional)
You can also optionally use OpenAI API models (the non-thinking versions). If you want to work on optimising performance, we've got LangSmith in here for tracing as well.
```bash
nano .env
```

Add your API keys:
```env
OPENAI_API_KEY=your_api_key_here
LANGCHAIN_API_KEY=your_api_key_here
LANGCHAIN_PROJECT=FastChart
LANGCHAIN_TRACING_V2=true
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
```

### To run the Gradio UI

```bash
python run_fastchart.py
```
The application will launch at `http://127.0.0.1:7861`

### To run the FastAPI server

```bash
uvicorn api_server:app --host 0.0.0.0 --port 8001
```
The API will be available at `http://localhost:8001`

#### API Usage

**Generate Mermaid syntax:**
```bash
curl -X POST "http://localhost:8001/generate-mermaid" \
     -H "Content-Type: application/json" \
     -d '{"text": "Check the weather. If sunny, go outside. Otherwise stay inside.", "model": "qwen/qwen3-4b-2507"}'
```

**List available models:**
```bash
curl "http://localhost:8001/models"
```

**Health check:**
```bash
curl "http://localhost:8001/health"
```

