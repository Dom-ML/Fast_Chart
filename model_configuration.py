from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import re
import os

# Load environment variables
load_dotenv()

# Conditionally enable LangSmith tracing without changing behavior if key is absent
_langsmith_api_key = os.getenv("LANGCHAIN_API_KEY")
if _langsmith_api_key:
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ.setdefault("LANGCHAIN_PROJECT", "FastChart")
else:
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

# Model configurations
LOCAL_MODELS = {
    'qwen3-14b-mlx': 'thinking', 
    'qwen/qwen3-4b-2507': 'non-thinking'
}

OPENAI_MODELS = {
    'gpt-4.1-2025-04-14': 'non-thinking', 
    'gpt-4.1-nano-2025-04-14': 'non-thinking'
}

class ModelManager:
    def __init__(self):
        self.current_model = None
        self.current_llm = None
        self.should_parse_thinking = False
    
    def setup_model(self, model_name, enable_thinking):
        """Setup the model and thinking configuration."""
        self.current_model = model_name
        
        # Determine if it's a local or API model
        is_local = model_name in LOCAL_MODELS
        model_dict = LOCAL_MODELS if is_local else OPENAI_MODELS
        
        # Setup LLM
        if is_local:
            self.current_llm = ChatOpenAI(
                model=model_name, 
                temperature=0, 
                base_url="http://localhost:1234/v1",
                api_key="n/a"
            )
        else:
            self.current_llm = ChatOpenAI(model=model_name, temperature=0)
        
        # Setup thinking parsing
        self.should_parse_thinking = (enable_thinking and 
                                     is_local and 
                                     model_dict.get(model_name) == 'thinking')
        
        return self.current_llm
    
    def parse_thinking_tokens(self, text: str) -> str:
        """Simple parser to extract content after thinking tokens."""
        if not self.should_parse_thinking:
            return text
            
        # Look for thinking patterns and extract final answer
        thinking_patterns = [
            r'<think>.*?</think>\s*(.*)',
            r'<thinking>.*?</thinking>\s*(.*)',
            r'/think.*?\n(.*)',
        ]
        
        for pattern in thinking_patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return text

def get_all_models():
    """Get all available models."""
    return list(LOCAL_MODELS.keys()) + list(OPENAI_MODELS.keys())

def model_supports_thinking(model_name):
    """Check if a model supports thinking."""
    if model_name in LOCAL_MODELS:
        return LOCAL_MODELS[model_name] == 'thinking'
    return False