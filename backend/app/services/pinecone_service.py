"""
Pinecone Vector Database Service
Handles vector storage and similarity search for embeddings
"""
from typing import List, Optional, Dict, Any
from app.core.config import settings

# Lazy import Pinecone to avoid Windows readline issues
Pinecone = None
ServerlessSpec = None

def _import_pinecone():
    """Lazy import Pinecone modules"""
    global Pinecone, ServerlessSpec
    if Pinecone is None:
        try:
            # pinecone-client v3+ - direct import
            from pinecone import Pinecone, ServerlessSpec
        except ImportError as e:
            # Provide helpful error message
            raise ImportError(
                f"Pinecone not properly installed. Run: pip install pinecone-client==3.0.0\n"
                f"Original error: {e}\n"
                f"If the error persists, try: pip uninstall pinecone pinecone-client && pip install pinecone-client==3.0.0"
            )
    return Pinecone, ServerlessSpec


class PineconeService:
    """Service for managing vectors in Pinecone"""
    
    def __init__(self):
        self.api_key = settings.PINECONE_API_KEY
        self.index_name = settings.PINECONE_INDEX_NAME
        self.dimension = settings.PINECONE_DIMENSION
        self.client: Optional[Pinecone] = None
        self.index = None
        self._initialized = False
    
    def _initialize(self):
        """Initialize Pinecone client and index (non-blocking)"""
        if self._initialized:
            return
        
        if not self.api_key:
            print("[WARN] Pinecone API key not set. Vector operations will be disabled.")
            return
        
        try:
            # Lazy import Pinecone
            Pinecone, ServerlessSpec = _import_pinecone()
            
            # Initialize Pinecone client
            self.client = Pinecone(api_key=self.api_key)
            
            # Check if index exists, create if not (non-blocking - don't wait)
            try:
                existing_indexes = [idx.name for idx in self.client.list_indexes()]
                
                if self.index_name not in existing_indexes:
                    print(f"Creating Pinecone index: {self.index_name} (this may take a moment...)")
                    _, ServerlessSpec = _import_pinecone()
                    self.client.create_index(
                        name=self.index_name,
                        dimension=self.dimension,
                        metric="cosine",
                        spec=ServerlessSpec(
                            cloud="aws",
                            region=settings.PINECONE_ENVIRONMENT
                        )
                    )
                    print(f"[OK] Pinecone index '{self.index_name}' creation initiated (will be ready shortly)")
                else:
                    print(f"[OK] Using existing Pinecone index: {self.index_name}")
                
                # Connect to index (non-blocking - will connect when needed)
                try:
                    self.index = self.client.Index(self.index_name)
                    self._initialized = True
                    print("[OK] Pinecone initialized successfully")
                except Exception as idx_error:
                    print(f"[WARN] Could not connect to index immediately: {idx_error}")
                    print("  Index will be connected on first use")
                    self._initialized = False
                    
            except Exception as idx_error:
                print(f"[WARN] Could not list/access indexes: {idx_error}")
                print("  Pinecone client initialized but index operations may fail")
                self._initialized = False
                
        except ImportError as e:
            print(f"[WARN] Pinecone package not available: {e}")
            print("  Vector operations will be disabled")
            self._initialized = False
        except Exception as e:
            print(f"[WARN] Warning: Could not initialize Pinecone: {e}")
            print("  Continuing without vector database...")
            self._initialized = False
    
    def upsert_vector(
        self,
        vector_id: str,
        vector: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Upsert a vector into Pinecone
        
        Args:
            vector_id: Unique identifier for the vector
            vector: Embedding vector (list of floats)
            metadata: Optional metadata dictionary
        
        Returns:
            True if successful
        """
        if not self._initialized:
            self._initialize()
        
        if not self.index:
            raise Exception("Pinecone index not initialized")
        
        try:
            # Ensure vector is the correct dimension
            if len(vector) != self.dimension:
                raise ValueError(
                    f"Vector dimension mismatch: expected {self.dimension}, got {len(vector)}"
                )
            
            # Prepare metadata (Pinecone has restrictions on metadata types)
            clean_metadata = self._clean_metadata(metadata) if metadata else {}
            
            # Upsert vector
            self.index.upsert(vectors=[(vector_id, vector, clean_metadata)])
            return True
            
        except Exception as e:
            print(f"Error upserting vector {vector_id}: {e}")
            raise
    
    def query_vectors(
        self,
        query_vector: List[float],
        top_k: int = 10,
        filter: Optional[Dict[str, Any]] = None,
        include_metadata: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Query similar vectors from Pinecone
        
        Args:
            query_vector: Query embedding vector
            top_k: Number of results to return
            filter: Optional metadata filter
            include_metadata: Whether to include metadata in results
        
        Returns:
            List of results with id, score, and optionally metadata
        """
        if not self._initialized:
            self._initialize()
        
        if not self.index:
            # Try to connect to index if not already connected
            if self.client:
                try:
                    self.index = self.client.Index(self.index_name)
                    self._initialized = True
                except Exception as e:
                    raise Exception(f"Pinecone index not available: {e}")
            else:
                raise Exception("Pinecone not initialized. Check PINECONE_API_KEY in .env")
        
        try:
            # Ensure vector is the correct dimension
            if len(query_vector) != self.dimension:
                raise ValueError(
                    f"Query vector dimension mismatch: expected {self.dimension}, got {len(query_vector)}"
                )
            
            # Query Pinecone
            results = self.index.query(
                vector=query_vector,
                top_k=top_k,
                filter=filter,
                include_metadata=include_metadata
            )
            
            # Format results
            formatted_results = []
            for match in results.matches:
                formatted_results.append({
                    "id": match.id,
                    "score": match.score,
                    "metadata": match.metadata if include_metadata else None
                })
            
            return formatted_results
            
        except Exception as e:
            print(f"Error querying vectors: {e}")
            raise
    
    def delete_vector(self, vector_id: str) -> bool:
        """
        Delete a vector from Pinecone
        
        Args:
            vector_id: ID of vector to delete
        
        Returns:
            True if successful
        """
        if not self._initialized:
            self._initialize()
        
        if not self.index:
            raise Exception("Pinecone index not initialized")
        
        try:
            self.index.delete(ids=[vector_id])
            return True
        except Exception as e:
            print(f"Error deleting vector {vector_id}: {e}")
            raise
    
    def delete_vectors(self, vector_ids: List[str]) -> bool:
        """
        Delete multiple vectors from Pinecone
        
        Args:
            vector_ids: List of vector IDs to delete
        
        Returns:
            True if successful
        """
        if not self._initialized:
            self._initialize()
        
        if not self.index:
            raise Exception("Pinecone index not initialized")
        
        try:
            self.index.delete(ids=vector_ids)
            return True
        except Exception as e:
            print(f"Error deleting vectors: {e}")
            raise
    
    def _clean_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clean metadata to ensure Pinecone compatibility
        Pinecone metadata must be:
        - String, int, float, bool, or list of these types
        - Max 40KB per vector
        """
        cleaned = {}
        for key, value in metadata.items():
            # Convert to Pinecone-compatible types
            if isinstance(value, (str, int, float, bool)):
                cleaned[key] = value
            elif isinstance(value, list):
                # Ensure list contains only compatible types
                cleaned[key] = [
                    item if isinstance(item, (str, int, float, bool)) else str(item)
                    for item in value
                ]
            elif value is None:
                continue  # Skip None values
            else:
                # Convert other types to string
                cleaned[key] = str(value)
        
        return cleaned


# Global instance
pinecone_service = PineconeService()
