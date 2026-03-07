from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchAny,
    MatchValue,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OllamaEmbeddings
from qdrant_client.http.exceptions import UnexpectedResponse
from typing import List, Dict, Any
import uuid
import requests
from ..core.config import settings


class VectorService:
    def __init__(self):
        self.client = None
        self.embeddings = None
        self.text_splitter = None
        self._initialized = False
    
    def _ensure_initialized(self):
        """Initialize services lazily"""
        if not self._initialized:
            self.client = QdrantClient(url=settings.QDRANT_URL)
            # Use Ollama for embeddings instead of Nomic
            self.embeddings = OllamaEmbeddings(
                model="nomic-embed-text",
                base_url=settings.OLLAMA_BASE_URL
            )
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=1000,
                chunk_overlap=200,
                length_function=len,
            )
            self._ensure_collection_exists()
            self._initialized = True
    
    def _ensure_collection_exists(self):
        """Ensure the Qdrant collection exists"""
        try:
            # Try creating the collection
            self.client.create_collection(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                vectors_config=VectorParams(
                    size=768,  # nomic-embed-text embedding size
                    distance=Distance.COSINE
                )
            )
            print(f"Collection `{settings.QDRANT_COLLECTION_NAME}` created.")
        except UnexpectedResponse as e:
            # 409 Conflict means the collection already exists
            if "already exists" in str(e):
                print(f"Collection `{settings.QDRANT_COLLECTION_NAME}` already exists. Skipping creation.")
            else:
                # Any other response error should be raised
                raise

    def add_content(self, content_id: int, text: str, metadata: Dict[str, Any]) -> str:
        """Add content to vector database"""
        self._ensure_initialized()
        # Split text into chunks
        chunks = self.text_splitter.split_text(text)
        
        # Generate embeddings for each chunk
        embeddings = self.embeddings.embed_documents(chunks)
        
        # Create points for Qdrant
        points = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())
            point_metadata = {
                "content_id": content_id,
                "chunk_index": i,
                "chunk_text": chunk,
                **metadata
            }
            
            points.append(PointStruct(
                id=point_id,
                vector=embedding,
                payload=point_metadata
            ))
        
        # Insert points into Qdrant
        self.client.upsert(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            points=points
        )
        
        return points[0].id if points else None
    
    def search_similar(self, query: str, content_ids: List[int] = None, limit: int = 5) -> List[Dict[str, Any]]:
        """Search for similar content"""
        self._ensure_initialized()
        # Generate query embedding
        query_embedding = self.embeddings.embed_query(query)
        
        # Build filter
        query_filter = None
        if content_ids:
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key="content_id",
                        match=MatchAny(any=content_ids)
                    )
                ]
            )
        
        # Search in Qdrant
        search_results = self.client.search(
            collection_name=settings.QDRANT_COLLECTION_NAME,
            query_vector=query_embedding,
            query_filter=query_filter,
            limit=limit
        )
        
        # Format results
        results = []
        for result in search_results:
            results.append({
                "content_id": result.payload["content_id"],
                "chunk_text": result.payload["chunk_text"],
                "chunk_index": result.payload["chunk_index"],
                "score": result.score,
                "metadata": {k: v for k, v in result.payload.items() 
                           if k not in ["content_id", "chunk_text", "chunk_index"]}
            })
        
        return results
    
    def delete_content(self, content_id: int):
        """Delete content from vector database for a given DB content_id"""
        self._ensure_initialized()
        try:
            delete_filter = Filter(
                must=[
                    FieldCondition(
                        key="content_id",
                        match=MatchValue(value=content_id)
                    )
                ]
            )
            self.client.delete(
                collection_name=settings.QDRANT_COLLECTION_NAME,
                points_selector=delete_filter
            )
        except Exception as e:
            # Log and continue; vector cleanup failures should not 500 the API
            print(f"Vector delete failed for content_id={content_id}: {e}")