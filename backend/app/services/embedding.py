"""
Embedding Service
Generates embeddings for text and images using Grok-1
"""
from typing import List, Optional
from openai import OpenAI
from app.core.config import settings
import base64
from PIL import Image
import io
import requests


class EmbeddingService:
    def __init__(self):
        # Initialize Grok client (OpenAI-compatible API)
        self.client = OpenAI(
            api_key=settings.GROK_API_KEY,
            base_url=settings.GROK_BASE_URL
        )
        self.model = "grok-beta"  # Adjust based on actual Grok model name

    async def generate_text_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using Grok-1
        
        Args:
            text: Text to embed
        
        Returns:
            List of floats representing the embedding vector
        """
        if not text:
            return []
        
        try:
            # Use OpenAI-compatible embedding endpoint
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            
            return response.data[0].embedding
        
        except Exception as e:
            print(f"Error generating text embedding: {e}")
            # Fallback: return empty embedding
            return []

    async def generate_image_caption(self, image_url: str) -> Optional[str]:
        """
        Generate caption for image using vision model
        
        Args:
            image_url: URL of the image
        
        Returns:
            Caption text or None
        """
        try:
            # Download image
            response = requests.get(image_url)
            if response.status_code != 200:
                return None
            
            image = Image.open(io.BytesIO(response.content))
            
            # Convert to base64
            buffered = io.BytesIO()
            image.save(buffered, format="PNG")
            img_base64 = base64.b64encode(buffered.getvalue()).decode()
            
            # Use vision model to generate caption
            # Note: Adjust based on actual Grok vision API
            vision_response = self.client.chat.completions.create(
                model="grok-vision-beta",  # Adjust model name
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Describe this image in detail, focusing on any UI elements, errors, or features visible."
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{img_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=200
            )
            
            caption = vision_response.choices[0].message.content
            return caption
        
        except Exception as e:
            print(f"Error generating image caption: {e}")
            return None

    async def generate_multimodal_embedding(
        self,
        text: str,
        image_urls: List[str] = None
    ) -> List[float]:
        """
        Generate embedding combining text and image captions
        
        Args:
            text: Text content
            image_urls: List of image URLs
        
        Returns:
            Combined embedding vector
        """
        # Generate text embedding
        text_embedding = await self.generate_text_embedding(text)
        
        if not image_urls:
            return text_embedding
        
        # Generate captions for images
        captions = []
        for image_url in image_urls:
            caption = await self.generate_image_caption(image_url)
            if caption:
                captions.append(caption)
        
        if not captions:
            return text_embedding
        
        # Combine text and captions
        combined_text = text
        if captions:
            combined_text += " " + " ".join(captions)
        
        # Generate combined embedding
        return await self.generate_text_embedding(combined_text)

    async def batch_generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch
        
        Args:
            texts: List of texts to embed
        
        Returns:
            List of embedding vectors
        """
        embeddings = []
        for text in texts:
            embedding = await self.generate_text_embedding(text)
            embeddings.append(embedding)
        
        return embeddings
