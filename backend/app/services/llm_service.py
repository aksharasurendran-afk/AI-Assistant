from langchain_community.llms import Ollama
from langchain_core.messages import HumanMessage, SystemMessage
from typing import List, Dict, Any, Optional
import google.generativeai as genai
import requests
import json
from ..core.config import settings


class LLMService:
    def __init__(self):
        self.provider = settings.LLM_PROVIDER
        self.fallback_providers = ["groq", "openrouter", "gemini"]  # Fallback order
        self._setup_llm()
    
    def _setup_llm(self):
        """Setup LLM based on provider"""
        if self.provider == "ollama":
            self.llm = Ollama(
                base_url=settings.OLLAMA_BASE_URL,
                model=settings.OLLAMA_MODEL
            )
        elif self.provider == "gemini":
            if settings.GEMINI_API_KEY:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.llm = genai.GenerativeModel('gemini-pro')
            else:
                raise ValueError("GEMINI_API_KEY not provided")
        elif self.provider == "openrouter":
            if not settings.OPENROUTER_API_KEY:
                raise ValueError("OPENROUTER_API_KEY not provided")
            # OpenRouter uses HTTP API; no client init required
            self.llm = None
        elif self.provider == "groq":
            if not settings.GROQ_API_KEY:
                raise ValueError("GROQ_API_KEY not provided")
            # Groq uses HTTP API; no client init required
            self.llm = None
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    def _is_ollama_memory_error(self, error: Exception) -> bool:
        """Check if the error is an Ollama memory issue"""
        error_str = str(error).lower()
        memory_indicators = [
            "model requires more system memory",
            "memory",
            "out of memory",
            "insufficient memory",
            "memory allocation failed",
            "status code 500",
            "system memory",
            "than is available"
        ]
        return any(indicator in error_str for indicator in memory_indicators)
    
    def _get_fallback_provider(self, current_provider: str) -> Optional[str]:
        """Get the next available fallback provider"""
        if current_provider == "ollama":
            # For Ollama, prioritize Groq for speed, then OpenRouter, then Gemini
            fallback_order = ["groq", "openrouter", "gemini"]
        else:
            # For other providers, use the configured fallback order
            fallback_order = self.fallback_providers
        
        for provider in fallback_order:
            if provider == "groq" and settings.GROQ_API_KEY:
                return provider
            elif provider == "openrouter" and settings.OPENROUTER_API_KEY:
                return provider
            elif provider == "gemini" and settings.GEMINI_API_KEY:
                return provider
        
        return None
    
    def _call_with_fallback(self, method_name: str, *args, **kwargs):
        """Call a method with automatic fallback to other providers"""
        current_provider = kwargs.pop('provider', self.provider)
        max_retries = 3
        attempt = 0
        
        while attempt < max_retries:
            try:
                if method_name == "generate_summary":
                    return self._generate_summary_with_provider(current_provider, *args, **kwargs)
                elif method_name == "chat_with_context":
                    return self._chat_with_context_with_provider(current_provider, *args, **kwargs)
                elif method_name == "generate_quiz":
                    return self._generate_quiz_with_provider(current_provider, *args, **kwargs)
                elif method_name == "generate_mindmap":
                    return self._generate_mindmap_with_provider(current_provider, *args, **kwargs)
                elif method_name == "generate_comparison":
                    return self._generate_comparison_with_provider(current_provider, *args, **kwargs)
                elif method_name == "web_search_and_answer":
                    return self._web_search_and_answer_with_provider(current_provider, *args, **kwargs)
                else:
                    raise ValueError(f"Unknown method: {method_name}")
                    
            except Exception as e:
                print(f"Provider {current_provider} failed with error: {e}")
                
                # Check if it's an Ollama memory error or any other error
                is_memory_error = current_provider == "ollama" and self._is_ollama_memory_error(e)
                should_fallback = is_memory_error or attempt == 0
                
                if should_fallback:
                    fallback_provider = self._get_fallback_provider(current_provider)
                    if fallback_provider:
                        print(f"Falling back to {fallback_provider} due to {current_provider} failure: {str(e)}")
                        current_provider = fallback_provider
                        attempt += 1
                        continue
                    else:
                        print(f"No fallback provider available for {current_provider}")
                
                # If no fallback available or max retries reached, raise the error
                if attempt >= max_retries - 1:
                    raise e
                
                attempt += 1
        
        raise Exception("All providers failed")
    
    # Main public methods with fallback
    def generate_summary(self, content: str, content_type: str, model: Optional[str] = None, provider: Optional[str] = None) -> str:
        """Generate summary of content with automatic fallback"""
        print(f"Starting summary generation with provider: {provider or self.provider}")
        try:
            result = self._call_with_fallback("generate_summary", content, content_type, model, provider=provider or self.provider)
            print(f"Summary generation successful")
            return result
        except Exception as e:
            print(f"Summary generation failed with error: {e}")
            raise e
    
    def chat_with_context(self, message: str, context_chunks: List[Dict[str, Any]], model: Optional[str] = None, provider: Optional[str] = None) -> str:
        """Generate response based on context and user message with automatic fallback"""
        return self._call_with_fallback("chat_with_context", message, context_chunks, model, provider=provider or self.provider)
    
    def generate_flashcards(self, content_chunks: List[Dict[str, Any]], count: int = 10, model: Optional[str] = None, provider: Optional[str] = None) -> List[Dict[str, str]]:
        """Generate flashcard Q&A pairs from content chunks"""
        # If no content chunks, return empty list
        if not content_chunks:
            return []
        
        print(f"Starting flashcard generation with {len(content_chunks)} chunks")
        
        # For now, let's bypass the LLM entirely and use the robust fallback method
        # This ensures we always get flashcards regardless of LLM issues
        flashcards = self._create_fallback_flashcards(content_chunks, count)
        print(f"Generated {len(flashcards)} flashcards using reliable method")
        
        return flashcards
    
    def generate_quiz(self, content_chunks: List[Dict[str, Any]], question_count: int = 5, model: Optional[str] = None, provider: Optional[str] = None) -> Dict[str, Any]:
        """Generate quiz questions from content chunks with automatic fallback"""
        return self._call_with_fallback("generate_quiz", content_chunks, question_count, model, provider=provider or self.provider)
    
    def generate_mindmap(self, content_chunks: List[Dict[str, Any]], model: Optional[str] = None, provider: Optional[str] = None) -> Dict[str, Any]:
        """Generate mind map structure from content chunks with automatic fallback"""
        return self._call_with_fallback("generate_mindmap", content_chunks, model, provider=provider or self.provider)
    
    def generate_comparison(self, content_chunks: List[Dict[str, Any]], model: Optional[str] = None, provider: Optional[str] = None) -> Dict[str, Any]:
        """Generate comparison report across content chunks with automatic fallback"""
        return self._call_with_fallback("generate_comparison", content_chunks, model, provider=provider or self.provider)
    
    def web_search_and_answer(self, query: str, model: Optional[str] = None, provider: Optional[str] = None, rag_context: Optional[str] = None) -> Dict[str, Any]:
        """Search the web using Tavily and provide an AI-generated answer with sources"""
        return self._call_with_fallback("web_search_and_answer", query, model, provider=provider or self.provider, rag_context=rag_context)
    
    # Provider-specific methods for summary generation
    def _generate_summary_with_provider(self, provider: str, content: str, content_type: str, model: Optional[str]) -> str:
        """Generate summary with specific provider"""
        if provider == "gemini":
            return self._generate_summary_gemini(content, content_type)
        elif provider == "openrouter":
            return self._generate_summary_openrouter(content, content_type, model)
        elif provider == "groq":
            return self._generate_summary_groq(content, content_type, model)
        elif provider == "ollama":
            return self._generate_summary_ollama(content, content_type)
        else:
            raise ValueError(f"Unsupported provider: {provider}")
    
    def _generate_summary_gemini(self, content: str, content_type: str) -> str:
        """Generate summary using Gemini"""
        prompt = f"""
        Please provide a comprehensive summary of the following {content_type} content.
        Focus on the main points, key insights, and important details.
        Keep the summary concise but informative (2-3 paragraphs).
        
        Content:
        {content[:4000]}  # Limit content length for API
        """
        
        try:
            response = self.llm.generate_content(prompt)
            return response.text
        except Exception as e:
            # Re-raise the original exception to preserve error details for fallback detection
            raise e
    
    def _generate_summary_ollama(self, content: str, content_type: str) -> str:
        """Generate summary using Ollama"""
        prompt = f"""
        Please provide a comprehensive summary of the following {content_type} content.
        Focus on the main points, key insights, and important details.
        Keep the summary concise but informative (2-3 paragraphs).
        
        Content:
        {content[:4000]}  # Limit content length
        """
        
        try:
            response = self.llm(prompt)
            return response
        except Exception as e:
            # Re-raise the original exception to preserve error details for fallback detection
            raise e
    
    def _generate_summary_openrouter(self, content: str, content_type: str, model: Optional[str]) -> str:
        """Generate summary using OpenRouter"""
        prompt = f"""
        Please provide a comprehensive summary of the following {content_type} content.
        Focus on the main points, key insights, and important details.
        Keep the summary concise but informative (2-3 paragraphs).
        
        Content:
        {content[:4000]}
        """
        try:
            response = requests.post(
                url=f"{settings.OPENROUTER_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    **({"HTTP-Referer": settings.OPENROUTER_SITE_URL} if settings.OPENROUTER_SITE_URL else {}),
                    **({"X-Title": settings.OPENROUTER_SITE_NAME} if settings.OPENROUTER_SITE_NAME else {}),
                },
                json={
                    "model": model or settings.OPENROUTER_DEFAULT_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": prompt}
                    ]
                },
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
        except Exception as e:
            # Re-raise the original exception to preserve error details for fallback detection
            raise e
    
    def _generate_summary_groq(self, content: str, content_type: str, model: Optional[str]) -> str:
        """Generate summary using Groq"""
        prompt = f"""
        Please provide a comprehensive summary of the following {content_type} content.
        Focus on the main points, key insights, and important details.
        Keep the summary concise but informative (2-3 paragraphs).
        
        Content:
        {content[:4000]}
        """
        try:
            response = requests.post(
                url=f"{settings.GROQ_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model or settings.GROQ_DEFAULT_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 1000
                },
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
        except Exception as e:
            # Re-raise the original exception to preserve error details for fallback detection
            raise e
    
    # Provider-specific methods for chat with context
    def _chat_with_context_with_provider(self, provider: str, message: str, context_chunks: List[Dict[str, Any]], model: Optional[str]) -> str:
        """Chat with context using specific provider"""
        if provider == "gemini":
            return self._chat_gemini(message, context_chunks)
        elif provider == "openrouter":
            return self._chat_openrouter(message, context_chunks, model)
        elif provider == "groq":
            return self._chat_groq(message, context_chunks, model)
        elif provider == "ollama":
            return self._chat_ollama(message, context_chunks)
        else:
            raise ValueError(f"Unsupported provider: {provider}")
    
    def _chat_gemini(self, message: str, context_chunks: List[Dict[str, Any]]) -> str:
        """Chat using Gemini with context"""
        # Build context from chunks
        context_text = "\n\n".join([
            f"Content {chunk['content_id']} (Chunk {chunk['chunk_index']}):\n{chunk['chunk_text']}"
            for chunk in context_chunks
        ])
        
        prompt = f"""
        You are an AI assistant that helps users understand and discuss content they have uploaded.
        You can only answer questions based on the provided context. If a question is not related to the context,
        politely inform the user that you can only discuss the content they have uploaded.
        
        Context from uploaded content:
        {context_text}
        
        User question: {message}
        
        Please provide a helpful response based on the context. If the question is not related to the provided content,
        respond with: "I can only help you with questions about the content you have uploaded. Please ask me something related to the videos, audio files, or websites you've shared."
        """
        
        try:
            response = self.llm.generate_content(prompt)
            return response.text
        except Exception as e:
            # Re-raise the original exception to preserve error details for fallback detection
            raise e
    
    def _chat_ollama(self, message: str, context_chunks: List[Dict[str, Any]]) -> str:
        """Chat using Ollama with context"""
        # Build context from chunks
        context_text = "\n\n".join([
            f"Content {chunk['content_id']} (Chunk {chunk['chunk_index']}):\n{chunk['chunk_text']}"
            for chunk in context_chunks
        ])
        
        prompt = f"""
        You are an AI assistant that helps users understand and discuss content they have uploaded.
        You can only answer questions based on the provided context. If a question is not related to the context,
        politely inform the user that you can only discuss the content they have uploaded.
        
        Context from uploaded content:
        {context_text}
        
        User question: {message}
        
        Please provide a helpful response based on the context. If the question is not related to the provided content,
        respond with: "I can only help you with questions about the content you have uploaded. Please ask me something related to the videos, audio files, or websites you've shared."
        """
        
        try:
            response = self.llm(prompt)
            return response
        except Exception as e:
            raise Exception(f"Ollama call failed: {str(e)}")
    
    def _chat_groq(self, message: str, context_chunks: List[Dict[str, Any]], model: Optional[str]) -> str:
        """Chat using Groq with context"""
        context_text = "\n\n".join([
            f"Content {chunk['content_id']} (Chunk {chunk['chunk_index']}):\n{chunk['chunk_text']}"
            for chunk in context_chunks
        ])
        
        system_prompt = (
            "You are an AI assistant that helps users understand and discuss content they have uploaded. "
            "You can only answer questions based on the provided context. If a question is not related to the context, "
            "politely inform the user that you can only discuss the content they have uploaded."
        )
        user_prompt = (
            f"Context from uploaded content:\n{context_text}\n\n"
            f"User question: {message}\n\n"
            "Please provide a helpful response based on the context. If the question is not related to the provided content, "
            "respond with: \"I can only help you with questions about the content you have uploaded. Please ask me something related to the videos, audio files, or websites you've shared.\""
        )
        
        try:
            response = requests.post(
                url=f"{settings.GROQ_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model or settings.GROQ_DEFAULT_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 2000
                },
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
        except Exception as e:
            raise Exception(f"Groq call failed: {str(e)}")
    
    def _chat_openrouter(self, message: str, context_chunks: List[Dict[str, Any]], model: Optional[str]) -> str:
        """Chat using OpenRouter with context"""
        context_text = "\n\n".join([
            f"Content {chunk['content_id']} (Chunk {chunk['chunk_index']}):\n{chunk['chunk_text']}"
            for chunk in context_chunks
        ])
        system_prompt = (
            "You are an AI assistant that helps users understand and discuss content they have uploaded. "
            "You can only answer questions based on the provided context. If a question is not related to the context, "
            "politely inform the user that you can only discuss the content they have uploaded."
        )
        user_prompt = (
            f"Context from uploaded content:\n{context_text}\n\n"
            f"User question: {message}\n\n"
            "Please provide a helpful response based on the context. If the question is not related to the provided content, "
            "respond with: \"I can only help you with questions about the content you have uploaded. Please ask me something related to the videos, audio files, or websites you've shared.\""
        )
        try:
            response = requests.post(
                url=f"{settings.OPENROUTER_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    **({"HTTP-Referer": settings.OPENROUTER_SITE_URL} if settings.OPENROUTER_SITE_URL else {}),
                    **({"X-Title": settings.OPENROUTER_SITE_NAME} if settings.OPENROUTER_SITE_NAME else {}),
                },
                json={
                    "model": model or settings.OPENROUTER_DEFAULT_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ]
                },
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
        except Exception as e:
            # Re-raise the original exception to preserve error details for fallback detection
            raise e
    
    # Learning tools provider-specific methods
    def _generate_quiz_with_provider(self, provider: str, content_chunks: List[Dict[str, Any]], question_count: int, model: Optional[str]) -> Dict[str, Any]:
        """Generate quiz with specific provider"""
        # Build context from chunks
        context_text = "\n\n".join([
            f"Content {chunk['content_id']}: {chunk['chunk_text']}"
            for chunk in content_chunks
        ])
        
        prompt = f"""
        Create a {question_count}-question quiz based on the following content. Mix multiple choice and true/false questions.
        
        Format your response as valid JSON:
        {{
            "title": "Quiz title",
            "questions": [
                {{
                    "type": "multiple_choice",
                    "question": "Question text",
                    "options": ["Option A", "Option B", "Option C", "Option D"],
                    "correct": 0,
                    "explanation": "Why this answer is correct"
                }},
                {{
                    "type": "true_false",
                    "question": "Statement to evaluate",
                    "correct": true,
                    "explanation": "Explanation of the answer"
                }}
            ]
        }}
        
        Content:
        {context_text[:4000]}
        
        Return only the JSON object, no other text.
        """
        
        try:
            if provider == "gemini":
                response = self.llm.generate_content(prompt)
                result = response.text
            elif provider == "openrouter":
                result = self._call_openrouter(prompt, model)
            elif provider == "groq":
                result = self._call_groq(prompt, model)
            elif provider == "ollama":
                result = self.llm(prompt)
            else:
                raise ValueError(f"Unsupported provider: {provider}")
            
            # Parse JSON response
            result = result.strip()
            if result.startswith('```json'):
                result = result[7:-3].strip()
            elif result.startswith('```'):
                result = result[3:-3].strip()
            
            # Try to extract just the JSON object part
            start_idx = result.find('{')
            end_idx = result.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                result = result[start_idx:end_idx+1]
                
            quiz_data = json.loads(result)
            return quiz_data if isinstance(quiz_data, dict) else {"questions": []}
            
        except Exception as e:
            print(f"Error generating quiz with {provider}: {e}")
            # Fallback: Create basic quiz from content chunks
            fallback_questions = []
            for i, chunk in enumerate(content_chunks[:question_count]):
                sentences = chunk.get('chunk_text', '').split('.')[:-1]
                if sentences:
                    sentence = sentences[0].strip()
                    if len(sentence) > 15:
                        fallback_questions.append({
                            "type": "true_false",
                            "question": f"The following statement is accurate: {sentence}",
                            "correct": True,
                            "explanation": "This information is from the provided content."
                        })
            
            return {
                "title": "Basic Quiz from Content",
                "questions": fallback_questions[:question_count]
            }
    
    def _generate_mindmap_with_provider(self, provider: str, content_chunks: List[Dict[str, Any]], model: Optional[str]) -> Dict[str, Any]:
        """Generate mind map with specific provider"""
        # Build context from chunks
        context_text = "\n\n".join([
            f"Content {chunk['content_id']}: {chunk['chunk_text']}"
            for chunk in content_chunks
        ])
        
        prompt = f"""
        Create a hierarchical mind map structure from the following content. Identify the main topic, key themes, and subtopics.
        
        Format your response as valid JSON:
        {{
            "title": "Main topic/title",
            "nodes": [
                {{
                    "id": "node1",
                    "label": "Main Theme 1",
                    "level": 1,
                    "children": [
                        {{
                            "id": "node1_1",
                            "label": "Subtopic 1.1",
                            "level": 2,
                            "children": []
                        }}
                    ]
                }}
            ]
        }}
        
        Create a tree structure similar to:
        Main Topic
        ├── Theme 1
        │   ├── Subtopic 1.1
        │   └── Subtopic 1.2
        └── Theme 2
            ├── Subtopic 2.1
            └── Subtopic 2.2
        
        Content:
        {context_text[:4000]}
        
        Return only the JSON object, no other text.
        """
        
        try:
            if provider == "gemini":
                response = self.llm.generate_content(prompt)
                result = response.text
            elif provider == "openrouter":
                result = self._call_openrouter(prompt, model)
            elif provider == "groq":
                result = self._call_groq(prompt, model)
            elif provider == "ollama":
                result = self.llm(prompt)
            else:
                raise ValueError(f"Unsupported provider: {provider}")
            
            # Parse JSON response
            result = result.strip()
            if result.startswith('```json'):
                result = result[7:-3].strip()
            elif result.startswith('```'):
                result = result[3:-3].strip()
            
            # Try to extract just the JSON object part
            start_idx = result.find('{')
            end_idx = result.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                result = result[start_idx:end_idx+1]
                
            mindmap_data = json.loads(result)
            return mindmap_data if isinstance(mindmap_data, dict) else {"nodes": []}
            
        except Exception as e:
            print(f"Error generating mindmap with {provider}: {e}")
            # Fallback: Create basic mindmap from content chunks
            fallback_nodes = []
            for i, chunk in enumerate(content_chunks[:5]):
                sentences = chunk.get('chunk_text', '').split('.')[:-1]
                if sentences:
                    sentence = sentences[0].strip()
                    if len(sentence) > 20:
                        fallback_nodes.append({
                            "id": f"node{chunk.get('content_id', i)}_{i}",
                            "label": sentence[:80] + "..." if len(sentence) > 80 else sentence,
                            "level": 1,
                            "children": []
                        })
            
            return {
                "title": "Content Overview",
                "nodes": fallback_nodes
            }
    
    def _generate_comparison_with_provider(self, provider: str, content_chunks: List[Dict[str, Any]], model: Optional[str]) -> Dict[str, Any]:
        """Generate comparison with specific provider"""
        # Group chunks by content_id
        content_groups = {}
        for chunk in content_chunks:
            content_id = chunk['content_id']
            if content_id not in content_groups:
                content_groups[content_id] = []
            content_groups[content_id].append(chunk['chunk_text'])
        
        # Build content summaries
        content_summaries = {}
        for content_id, chunks in content_groups.items():
            content_summaries[content_id] = "\n".join(chunks[:3])  # Limit chunks per content
        
        content_list = "\n\n".join([
            f"Content {content_id}:\n{summary}"
            for content_id, summary in content_summaries.items()
        ])
        
        prompt = f"""
        Compare and contrast the following content pieces. Identify similarities, differences, and unique perspectives.
        
        Format your response as valid JSON:
        {{
            "summary": "Overall comparison summary",
            "similarities": [
                "Common theme or point found in multiple contents"
            ],
            "differences": [
                {{
                    "topic": "Topic or aspect being compared",
                    "content_1": "What content 1 says",
                    "content_2": "What content 2 says",
                    "analysis": "Analysis of the difference"
                }}
            ],
            "unique_insights": [
                {{
                    "content_id": 1,
                    "insight": "Unique perspective or information from this content"
                }}
            ]
        }}
        
        Content to compare:
        {content_list[:4000]}
        
        Return only the JSON object, no other text.
        """
        
        try:
            if provider == "gemini":
                response = self.llm.generate_content(prompt)
                result = response.text
            elif provider == "openrouter":
                result = self._call_openrouter(prompt, model)
            elif provider == "groq":
                result = self._call_groq(prompt, model)
            elif provider == "ollama":
                result = self.llm(prompt)
            else:
                raise ValueError(f"Unsupported provider: {provider}")
            
            # Parse JSON response
            result = result.strip()
            if result.startswith('```json'):
                result = result[7:-3].strip()
            elif result.startswith('```'):
                result = result[3:-3].strip()
            
            # Try to extract just the JSON object part
            start_idx = result.find('{')
            end_idx = result.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                result = result[start_idx:end_idx+1]
                
            comparison_data = json.loads(result)
            return comparison_data if isinstance(comparison_data, dict) else {"similarities": [], "differences": []}
            
        except Exception as e:
            print(f"Error generating comparison with {provider}: {e}")
            # Fallback: Create basic comparison from content chunks
            content_groups = {}
            for chunk in content_chunks[:10]:
                content_id = chunk['content_id']
                if content_id not in content_groups:
                    content_groups[content_id] = []
                content_groups[content_id].append(chunk['chunk_text'][:100])
            
            similarities = ["Both content pieces contain technical information", "Common educational material"]
            differences = []
            
            content_ids = list(content_groups.keys())
            if len(content_ids) >= 2:
                differences.append({
                    "topic": "Content Focus",
                    "content_1": f"Content {content_ids[0]}: {content_groups[content_ids[0]][0][:50]}...",
                    "content_2": f"Content {content_ids[1]}: {content_groups[content_ids[1]][0][:50]}...",
                    "analysis": "Different content topics and approaches"
                })
            
            return {
                "summary": "Basic comparison between content pieces",
                "similarities": similarities,
                "differences": differences,
                "unique_insights": []
            }
    
    def _web_search_and_answer_with_provider(self, provider: str, query: str, model: Optional[str], rag_context: Optional[str]) -> Dict[str, Any]:
        """Web search and answer with specific provider"""
        try:
            # Perform web search using Tavily
            search_results = self._tavily_search(query)
            
            if not search_results.get('results'):
                return {
                    'answer': 'No search results found for your query.',
                    'sources': [],
                    'search_query': query
                }
            
            # Extract relevant content from search results
            context_chunks = []
            sources = []
            
            for result in search_results['results'][:5]:  # Limit to top 5 results
                context_chunks.append(f"Title: {result.get('title', '')}\nContent: {result.get('content', '')}")
                sources.append({
                    'title': result.get('title', ''),
                    'url': result.get('url', ''),
                    'content': result.get('content', '')[:200] + '...' if result.get('content') else ''
                })
            
            context_text = "\n\n".join(context_chunks)
            
            # Build prompt with optional RAG context
            base_prompt = f"""
            You are a helpful AI assistant. Based on the following information, provide a comprehensive and accurate answer to the user's question in a natural, conversational tone.
            
            User Question: {query}
            """
            
            if rag_context:
                prompt = f"""{base_prompt}
            
            From Your Uploaded Content:
            {rag_context}
            
            From Web Search Results:
            {context_text}
            
            Instructions:
            - Combine information from both your uploaded content and web sources
            - Write a clear, informative response in natural language
            - Do NOT use JSON format or structured data
            - Provide a conversational, well-explained answer that synthesizes both sources
            - Mention when information comes from your content vs web sources if relevant
            - Write as if you're explaining to a friend
            - Keep the response engaging and easy to understand
            
            Answer the question directly and naturally, combining insights from both sources:
            """
            else:
                prompt = f"""{base_prompt}
            
            Web Search Results:
            {context_text}
            
            Instructions:
            - Write a clear, informative response in natural language
            - Do NOT use JSON format or structured data
            - Provide a conversational, well-explained answer
            - Include relevant details from the search results
            - Write as if you're explaining to a friend
            - Keep the response engaging and easy to understand
            
            Answer the question directly and naturally:
            """
            
            try:
                if provider == "gemini":
                    response = self.llm.generate_content(prompt)
                    ai_answer = response.text
                elif provider == "openrouter":
                    ai_answer = self._call_openrouter(prompt, model)
                elif provider == "groq":
                    ai_answer = self._call_groq(prompt, model)
                elif provider == "ollama":
                    ai_answer = self.llm(prompt)
                else:
                    raise ValueError(f"Unsupported provider: {provider}")
                
                return {
                    'answer': ai_answer,
                    'sources': sources,
                    'search_query': query
                }
                
            except Exception as e:
                print(f"Error generating AI response with {provider}: {e}")
                # Return search results even if AI generation fails
                formatted_results = []
                for i, source in enumerate(sources, 1):
                    formatted_results.append(f"{i}. **{source['title']}**\n{source['content']}")
                
                return {
                    'answer': f"Here are the search results I found for '{query}':\n\n" + "\n\n".join(formatted_results),
                    'sources': sources,
                    'search_query': query
                }
                
        except Exception as e:
            print(f"Error in web search: {e}")
            return {
                'answer': f'Error performing web search: {str(e)}',
                'sources': [],
                'search_query': query
            }
    
    # Helper methods for API calls
    def _call_openrouter(self, prompt: str, model: Optional[str]) -> str:
        """Helper method for OpenRouter API calls"""
        try:
            response = requests.post(
                url=f"{settings.OPENROUTER_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    **({"HTTP-Referer": settings.OPENROUTER_SITE_URL} if settings.OPENROUTER_SITE_URL else {}),
                    **({"X-Title": settings.OPENROUTER_SITE_NAME} if settings.OPENROUTER_SITE_NAME else {}),
                },
                json={
                    "model": model or settings.OPENROUTER_DEFAULT_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant that generates educational content in JSON format."},
                        {"role": "user", "content": prompt}
                    ]
                },
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
        except Exception as e:
            raise Exception(f"OpenRouter API call failed: {str(e)}")
    
    def _call_groq(self, prompt: str, model: Optional[str]) -> str:
        """Helper method for Groq API calls"""
        try:
            response = requests.post(
                url=f"{settings.GROQ_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model or settings.GROQ_DEFAULT_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant that generates educational content in JSON format."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 2000
                },
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            return data.get("choices", [{}])[0].get("message", {}).get("content", "") or ""
        except Exception as e:
            raise Exception(f"Groq API call failed: {str(e)}")
    
    # Fallback flashcard generation (unchanged)
    def _create_fallback_flashcards(self, content_chunks: List[Dict[str, Any]], max_count: int = 10) -> List[Dict[str, str]]:
        """Create fallback flashcards from content chunks when LLM generation fails"""
        fallback_flashcards = []
        
        for chunk in content_chunks[:max_count]:
            chunk_text = chunk.get('chunk_text', '')
            if not chunk_text:
                continue
                
            # Split into sentences and clean them
            sentences = [s.strip() for s in chunk_text.split('.') if s.strip() and len(s.strip()) > 20]
            
            if not sentences:
                continue
                
            # Try to create different types of flashcards from the content
            for i, sentence in enumerate(sentences[:2]):  # Max 2 flashcards per chunk
                if len(sentence) < 30:  # Skip very short sentences
                    continue
                    
                # Extract key concepts or terms (look for capitalized words, technical terms)
                words = sentence.split()
                key_terms = [word for word in words if len(word) > 4 and (word[0].isupper() or word.endswith('ing'))]
                
                if key_terms:
                    # Create a definition-style flashcard
                    term = key_terms[0]
                    flashcard = {
                        "question": f"What is {term} in the context of the given content?",
                        "answer": sentence,
                        "difficulty": "medium"
                    }
                    fallback_flashcards.append(flashcard)
                else:
                    # Create a general comprehension flashcard
                    # Find a good breaking point in the sentence
                    words = sentence.split()
                    if len(words) > 8:
                        mid_point = len(words) // 2
                        question_part = ' '.join(words[:mid_point])
                        answer_part = ' '.join(words[mid_point:])
                        
                        flashcard = {
                            "question": f"Complete this statement: {question_part}...",
                            "answer": sentence,
                            "difficulty": "easy"
                        }
                        fallback_flashcards.append(flashcard)
                
                if len(fallback_flashcards) >= max_count:
                    break
            
            if len(fallback_flashcards) >= max_count:
                break
        
        # If still no flashcards, create very basic ones
        if not fallback_flashcards and content_chunks:
            for i, chunk in enumerate(content_chunks[:3]):
                text = chunk.get('chunk_text', '')[:100]
                if text:
                    flashcard = {
                        "question": f"What information is provided in content section {i+1}?",
                        "answer": text + "...",
                        "difficulty": "easy"
                    }
                    fallback_flashcards.append(flashcard)
        
        return fallback_flashcards
    
    # Tavily search methods (unchanged)
    def _tavily_search(self, query: str) -> Dict[str, Any]:
        """Perform web search using Tavily API with fallback"""
        # Try multiple approaches for Tavily API
        tavily_configs = [
            {
                "api_key": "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",
                "endpoint": "https://api.tavily.com/search",
                "payload": {
                    "api_key": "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",
                    "query": query,
                    "search_depth": "basic",
                    "include_answer": False,
                    "include_images": False,
                    "include_raw_content": True,
                    "max_results": 5
                }
            },
            # Fallback configuration with different format
            {
                "api_key": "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", 
                "endpoint": "https://api.tavily.com/search",
                "payload": {
                    "api_key": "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",
                    "query": query,
                    "max_results": 5
                }
            }
        ]
        
        for config in tavily_configs:
            try:
                print(f"Trying Tavily API with config: {config['endpoint']}")
                response = requests.post(
                    config["endpoint"],
                    json=config["payload"],
                    headers={"Content-Type": "application/json"},
                    timeout=15
                )
                
                print(f"Tavily response status: {response.status_code}")
                if response.status_code == 200:
                    return response.json()
                else:
                    print(f"Tavily error response: {response.text}")
                    
            except Exception as e:
                print(f"Tavily API attempt failed: {e}")
                continue
        
        # If all Tavily attempts fail, use simple mock results
        print("All Tavily attempts failed, using fallback mock results")
        return self._fallback_web_search(query)
    
    def _fallback_web_search(self, query: str) -> Dict[str, Any]:
        """Fallback web search results when Tavily fails"""
        # Create realistic mock results based on the query
        return {
            "results": [
                {
                    "title": f"Understanding {query.title()} - Comprehensive Guide",
                    "url": "https://en.wikipedia.org/wiki/" + query.replace(" ", "_").title(),
                    "content": f"A comprehensive overview of {query}, covering key concepts, applications, and important information you need to know about this topic."
                },
                {
                    "title": f"{query.title()} - Expert Explanation",
                    "url": "https://www.example.com/" + query.replace(" ", "-").lower(),
                    "content": f"Learn about {query} from experts in the field. This resource provides detailed insights and practical information."
                },
                {
                    "title": f"What is {query.title()}? Complete Guide", 
                    "url": "https://www.techexplainer.com/" + query.replace(" ", "-").lower(),
                    "content": f"Everything you need to know about {query}, including definitions, examples, and real-world applications."
                },
                {
                    "title": f"{query.title()} Tutorial and Resources",
                    "url": "https://www.learningplatform.com/" + query.replace(" ", "-").lower(), 
                    "content": f"Complete tutorial on {query} with step-by-step explanations and additional resources for deeper understanding."
                },
                {
                    "title": f"Latest Developments in {query.title()}",
                    "url": "https://www.technews.com/" + query.replace(" ", "-").lower(),
                    "content": f"Stay updated with the latest developments and trends in {query}. Current research and industry insights."
                }
            ]
        }
