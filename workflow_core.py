import os
import base64
from contextlib import asynccontextmanager
from pathlib import Path

from agent_framework import WorkflowBuilder
from agent_framework.azure import AzureAIAgentClient
from agent_framework.models import ImageContentBlock, ImageUrl
from azure.identity.aio import DefaultAzureCredential, ManagedIdentityCredential


def get_credential():
    """Will use Managed Identity when running in Azure, otherwise falls back to DefaultAzureCredential."""
    return (
        ManagedIdentityCredential()
        if os.getenv("MSI_ENDPOINT")
        else DefaultAzureCredential()
    )


def encode_image_to_base64(image_path: str) -> str:
    """Encode a local image file to base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def get_image_media_type(image_path: str) -> str:
    """Get the media type based on file extension."""
    extension = Path(image_path).suffix.lower()
    media_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
    }
    return media_types.get(extension, "image/jpeg")


def create_image_content(image_path: str) -> ImageContentBlock:
    """Create an ImageContentBlock from a local image file."""
    base64_image = encode_image_to_base64(image_path)
    media_type = get_image_media_type(image_path)
    data_url = f"data:{media_type};base64,{base64_image}"
    return ImageContentBlock(image_url=ImageUrl(url=data_url))


@asynccontextmanager
async def create_agents():
    async with (
        get_credential() as credential,
        AzureAIAgentClient(credential=credential) as vision_client,
    ):
        vision_agent = vision_client.create_agent(
            name="VisionAssistant",
            instructions="""You are an intelligent vision assistant. You can analyze images and respond to questions about them.
When given an image, describe what you see in detail and answer any questions the user has about the image.
Be helpful, accurate, and provide insightful observations about the visual content.""",
        )
        yield vision_agent


def create_workflow(vision_agent, as_agent: bool = True):
    workflow = (
        WorkflowBuilder(name="VisionWorkflow")
        .register_agent(lambda: vision_agent, name="VisionAssistant", output_response=True)
        .set_start_executor("VisionAssistant")
        .build()
    )

    return workflow.as_agent() if as_agent else workflow
