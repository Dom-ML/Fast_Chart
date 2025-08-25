import gradio as gr
from generator import generate_mermaid_chart, get_all_models, model_supports_thinking


def update_thinking_toggle(model_name):
    """Update thinking toggle based on selected model."""
    supports_thinking = model_supports_thinking(model_name)
    return gr.Checkbox(
        value=supports_thinking,
        interactive=supports_thinking,
        label="Enable Thinking" + (" (Available)" if supports_thinking else " (Not Available)")
    )



def create_gradio_app():
    """Create the Gradio interface."""
    with gr.Blocks(title="Mermaid Chart Generator") as app:
        gr.Markdown("# FastChart")
        gr.Markdown("Generate Mermaid flowcharts from natural language  ")

        with gr.Row():
            with gr.Column():
                user_input = gr.Textbox(
                    label="Flow Chart Description",
                    placeholder="Describe your process (e.g., 'Check the weather outside. If it's raining, put on a rain jacket, otherwise wear any jacket. Then pack bag.')",
                    lines=4,
                    value="I go to the gym. I drink water. If I'm not tired, I'll stay long. If I am tired, I'll stay short. After the gym, then I go outside for a walk."
                )

                model_dropdown = gr.Dropdown(choices=get_all_models(), value="qwen3-14b-mlx", label="Select Model", info="Choose between local and API models")
                thinking_toggle = gr.Checkbox(value=True, label="Enable Thinking (Available)", info="Parse thinking tokens (only available for certain local models)")
                generate_btn = gr.Button("Generate Mermaid Chart", variant="primary")
                status_animation = gr.Image(label="Status", height=350, interactive=False, value="gifs/thinking.gif")
            
            with gr.Column():
                code_output = gr.Code(label="Generated Mermaid Code", language="markdown", lines=6)
                image_output = gr.Image(label="Generated Chart", height=465)
        
        # Update thinking toggle when model changes
        model_dropdown.change(fn=update_thinking_toggle,inputs=[model_dropdown], outputs=[thinking_toggle])
        
        # Generate chart when button clicked
        def generate_with_animation(user_input, model_name, enable_thinking):
            """Show cooking gif first, then generate chart."""
            # First yield the cooking gif
            yield "", None, "gifs/cooking.gif"

            result = generate_mermaid_chart(user_input, model_name, enable_thinking)
            code_display = f"```mermaid\n{result['mermaid_code']}\n```" if result['mermaid_code'] else ""
            success = (result['mermaid_code'] and result['image_path']) or "✅ Success!" in result['message']
            
            if success:
                status_gif = "gifs/pass.gif"
            else:
                status_gif = "gifs/fail.gif"

            yield code_display, result['image_path'] if result['image_path'] else None, status_gif
        
        generate_btn.click(fn=generate_with_animation, inputs=[user_input, model_dropdown, thinking_toggle],
                           outputs=[code_output, image_output, status_animation])
    return app

if __name__ == "__main__":
    print("Starting Mermaid Chart Generator UI...")
    print("Available models:", get_all_models())
    
    app = create_gradio_app()
    print("Launching Gradio app...")
    app.launch(share=False, server_name="127.0.0.1", server_port=7861, show_error=True, quiet=False)
