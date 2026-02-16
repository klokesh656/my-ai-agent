import asyncio
import os

from agent_framework import AgentRunUpdateEvent
from agent_framework.observability import configure_otel_providers
from dotenv import load_dotenv
from workflow_core import create_agents, create_workflow, create_image_content

load_dotenv(override=True)


async def main() -> None:
    """
    Vision assistant workflow that can analyze images.
    Executing this module initiates the workflow and streams events to the terminal.

    Environment variables required:
    - AZURE_AI_PROJECT_ENDPOINT: Your Microsoft Foundry project endpoint
    - AZURE_AI_MODEL_DEPLOYMENT_NAME: Your Microsoft Foundry model deployment name (must support vision, e.g., gpt-4o)
    """

    # Initialize observability for visualization.
    # Set enable_sensitive_data to True to include sensitive information such as prompts and responses.
    configure_otel_providers(vs_code_extension_port=4319, enable_sensitive_data=False)

    async with create_agents() as vision_agent:
        workflow = create_workflow(vision_agent, as_agent=False)

        print("=" * 60)
        print("Vision Assistant - Image Analysis")
        print("=" * 60)
        print("\nYou can:")
        print("  1. Enter an image path to analyze it")
        print("  2. Type a question about the image")
        print("  3. Type 'quit' to exit")
        print("-" * 60)

        while True:
            # Get image path from user
            image_path = input("\nEnter image path (or 'quit' to exit): ").strip()
            
            if image_path.lower() == 'quit':
                print("Goodbye!")
                break
            
            # Validate image path
            if not os.path.exists(image_path):
                print(f"Error: File not found: {image_path}")
                continue
            
            # Get user question about the image
            question = input("What would you like to know about this image? ").strip()
            if not question:
                question = "Please describe this image in detail."

            try:
                # Create image content block
                image_content = create_image_content(image_path)
                
                # Create message content with both text and image
                message_content = [question, image_content]

                # Run the agent and stream events
                print("\n" + "-" * 60)
                print("Assistant:", end=" ", flush=True)
                
                async for event in workflow.run_stream(message_content):
                    if isinstance(event, AgentRunUpdateEvent):
                        print(event.data, end="", flush=True)
                
                print("\n" + "-" * 60)
                
            except Exception as e:
                print(f"\nError processing image: {e}")


if __name__ == "__main__":
    asyncio.run(main())
