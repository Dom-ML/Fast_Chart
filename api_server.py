from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from generator import generate_mermaid_api
from model_configuration import get_all_models

app = FastAPI(title="FastChart API", description="Convert text to Mermaid syntax")

class GenerateRequest(BaseModel):
    text: str
    model: str = "qwen3-14b-mlx"

class GenerateResponse(BaseModel):
    mermaid_code: str
    success: bool
    message: str

@app.post("/generate-mermaid", response_model=GenerateResponse)
async def generate_mermaid(request: GenerateRequest):
    """Generate Mermaid syntax from natural language text."""
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text input cannot be empty")

    if request.model not in get_all_models():
        raise HTTPException(status_code=400, detail=f"Invalid model. Available models: {get_all_models()}")

    try:
        result = generate_mermaid_api(request.text, request.model)
        return GenerateResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

@app.get("/models")
async def list_models():
    """List available models."""
    return {"models": get_all_models()}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)