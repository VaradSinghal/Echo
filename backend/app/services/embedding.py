"""
Embedding Service
Generates embeddings for text and images using Google Gemini
"""
from typing import List, Optional
import google.generativeai as genai
from app.core.config import settings
import base64
from PIL import Image
import io
import requests


class EmbeddingService:
    def __init__(self):
        # Initialize Gemini client
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model = settings.GEMINI_EMBEDDING_MODEL
            self.vision_model = settings.GEMINI_VISION_MODEL
        else:
            print("[WARN] GEMINI_API_KEY not found in settings. Embeddings will fail.")
            self.model = None

    async def generate_text_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text using Gemini
        
        Args:
            text: Text to embed
        
        Returns:
            List of floats representing the embedding vector
        """
        if not text or not self.model:
            return []
        
        try:
            # Generate embedding using Gemini
            result = genai.embed_content(
                model=self.model,
                content=text,
                task_type="retrieval_document",
                title="Echo Feedback"
            )
            
            return result['embedding']
        
        except Exception as e:
            print(f"Error generating text embedding: {e}")
            # Fallback: return empty embedding
            return []

    async def generate_image_caption(self, image_url: str) -> Optional[str]:
        """
        Generate caption for image using Gemini vision model
        
        Args:
            image_url: URL of the image
        
        Returns:
            Caption text or None
        """
        if not self.model:
            return None
            
        try:
            # Download image
            response = requests.get(image_url)
            if response.status_code != 200:
                return None
            
            image = Image.open(io.BytesIO(response.content))
            
            # Use Gemini Vision (or 1.5 flash)
            model = genai.GenerativeModel('gemini-1.5-flash') # Newer model supports images well
            
            response = model.generate_content([
                "Describe this image in detail, focusing on any UI elements, errors, or features visible.",
                image
            ])
            
            return response.text
        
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
