from langchain_core.tools import tool
from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent
from datetime import datetime
import re
from pathlib import Path
from validator import MermaidValidator
from model_configuration import ModelManager, get_all_models, model_supports_thinking
from mermaid_cli import render_mermaid_file_sync
from tempfile import NamedTemporaryFile


model_manager = ModelManager()

class ChartGenerationSession:
    """Manages state for a single chart generation session."""
    def __init__(self):
        self.iteration_count = 0
        self.is_completed = False
        self.saved_files = {}
    
    def increment_iteration(self):
        self.iteration_count += 1
        return self.iteration_count
    
    def mark_completed(self, md_path, image_path, mermaid_code):
        self.is_completed = True
        self.saved_files = {
            'md_path': md_path,
            'image_path': image_path,
            'mermaid_code': mermaid_code
        }

# Session instance - will be reset for each generation
current_session = ChartGenerationSession()

@tool
def validate_mermaid_chart(chart_code: str) -> str:
    """Validates a Mermaid chart against official syntax guidelines."""
    clean_chart_code = model_manager.parse_thinking_tokens(chart_code)
    validator = MermaidValidator()
    return validator.validate_mermaid_chart(clean_chart_code)

@tool
def save_mermaid_chart(mermaid_code: str, description: str, chart_format: str = 'png') -> str:
    """Saves a Mermaid chart to markdown file and generates image in Mermaid charts subdirectory."""
    global current_session
    
    # Create subdirectory
    charts_dir = Path("Mermaid_charts")
    charts_dir.mkdir(exist_ok=True)
    
    # Create timestamped filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    base_name = re.sub(r'\W+', '_', description[:30])
    
    # Generate image
    image_filename = f"{base_name}_{timestamp}.{chart_format}"
    image_path = charts_dir / image_filename
    
    with NamedTemporaryFile("w+", suffix=".mmd", delete=False) as tmp:
        tmp.write(mermaid_code)
        tmp.flush()
    render_mermaid_file_sync(input_file=tmp.name, output_file=str(image_path), output_format=chart_format)
    
    # Save markdown file with code and reference to image
    md_filename = f"{base_name}_{timestamp}.md"
    md_path = charts_dir / md_filename
    
    with open(md_path, 'w') as f:
        f.write(f"# Mermaid Flowchart\n\n")
        f.write(f"**Description:** {description}\n\n")
        f.write(f"**Generated:** {timestamp}\n\n")
        f.write(f"## Mermaid Code\n\n")
        f.write(f"```mermaid\n{mermaid_code}\n```\n\n")
        f.write(f"## Generated Image\n\n")
        f.write(f"![Mermaid Chart]({image_filename})\n")
    
    # Clean up temp file
    Path(tmp.name).unlink()
    
    # Mark session as completed with file info
    current_session.mark_completed(str(md_path), str(image_path), mermaid_code)
    
    return f"SUCCESS: Chart saved to {md_path} and {image_path}. Generation complete!"

@tool
def track_iteration() -> str:
    """Internal tool to track iterations."""
    global current_session
    iteration_num = current_session.increment_iteration()
    
    if iteration_num > 3:
        # Force completion to stop the agent
        current_session.is_completed = True
        current_session.saved_files = {'md_path': '', 'image_path': '', 'mermaid_code': ''}
        raise Exception(f"Maximum iterations (3) reached. Stopping generation at iteration {iteration_num}.")
    
    return f"Starting iteration {iteration_num} of maximum 33 iterations."


def generate_mermaid_chart(user_input, model_name, enable_thinking):
    """Generate mermaid chart with selected model and settings. Returns dict with code, image_path, and message."""
    global current_session
    
    # Reset session for new generation
    current_session = ChartGenerationSession()
    
    try:
        # Setup model
        llm = model_manager.setup_model(model_name, enable_thinking)
        
        # Create agent with current model
        tools = [validate_mermaid_chart, save_mermaid_chart, track_iteration]
        agent_executor = create_react_agent(llm, tools)
        
        # Add thinking instruction only for models that support thinking
        thinking_instruction = ""
        if model_supports_thinking(model_name):
            thinking_instruction = "" if enable_thinking else " /no_think"
        
        prompt = f"Create a mermaid flowchart for this process: '{user_input}'. IMPORTANT: First call track_iteration to count this attempt. Generate the mermaid code, validate it using the validate_mermaid_chart tool, and if valid, save it using save_mermaid_chart. Stop immediately after successfully saving. Maximum 3 iterations allowed.{thinking_instruction}"
        messages = [HumanMessage(content=prompt)]

        config = {
            "recursion_limit": 9,
            "configurable": {"thread_id": "chart_generation"},
            "metadata": {"model_name": model_name},
            "tags": ["fastchart", "chart_generation"]
        } #Limit the number of tool calls to 3 x the number of tools i.e 3x3=9
        result = agent_executor.invoke({"messages": messages}, config=config)
        
        # Parse thinking tokens from final result if needed
        final_content = model_manager.parse_thinking_tokens(result['messages'][-1].content)
        
        # Check completion status from session state
        if current_session.is_completed:
            # Use saved file info from session
            mermaid_code = current_session.saved_files['mermaid_code']
            image_path = current_session.saved_files['image_path']
            success_message = f"✅ Success!\n\n{final_content}\n\n📊 Completed in {current_session.iteration_count} iteration(s)"
        else:
            # Generation failed - check if we hit iteration limit
            if current_session.iteration_count >= 3:  # Hit business logic limit
                failure_reason = "Maximum iterations (3) reached"
            else:
                failure_reason = "Agent failed to complete task"
            
            mermaid_code = ""
            image_path = ""
            success_message = f"❌ Generation failed: {failure_reason}\n\n{final_content}\n\n📊 Failed after {current_session.iteration_count} iteration(s)"

        return {"message": success_message, "mermaid_code": mermaid_code, "image_path": image_path}
        
    except Exception as e:
        error_message = f"❌ Error: {str(e)}\n\n📊 Failed after {current_session.iteration_count} iteration(s)"
        return {"message": error_message, "mermaid_code": "", "image_path": ""}


def generate_mermaid_api(user_input, model_name):
    """Generate mermaid chart for API. Returns dict with mermaid_code, success, and message."""
    # Reuse existing generation logic but without file saving
    result = generate_mermaid_chart(user_input, model_name, enable_thinking=False)

    # Transform the result for API format
    if result['mermaid_code']:
        return {
            "mermaid_code": result['mermaid_code'],
            "success": True,
            "message": "Successfully generated Mermaid syntax"
        }
    else:
        return {
            "mermaid_code": "",
            "success": False,
            "message": "Failed to generate valid Mermaid syntax"
        }



