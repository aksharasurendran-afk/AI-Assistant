"""
Agentic RAG Service
Implementation of the agentic RAG system following the LangGraph tutorial pattern
"""

from typing import Dict, Any, List, Literal, Optional
from pydantic import BaseModel, Field
import logging
import sys
import uuid
from datetime import datetime, timedelta
import re

# Get logger for this module
logger = logging.getLogger(__name__)

from langgraph.graph import MessagesState, StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from .agentic_retriever_tool import get_available_tools
from .llm_service import LLMService
from ..core.config import settings


class GradeDocuments(BaseModel):
    """Grade documents using a binary score for relevance check."""
    binary_score: str = Field(
        description="Relevance score: 'yes' if relevant, or 'no' if not relevant"
    )


class ConversationMemory:
    """Simple conversation memory storage"""
    
    def __init__(self, max_turns: int = 10, expire_minutes: int = 30):
        self.conversations = {}  # session_id -> conversation history
        self.max_turns = max_turns
        self.expire_minutes = expire_minutes
    
    def add_message(self, session_id: str, message):
        """Add message to conversation history"""
        if session_id not in self.conversations:
            self.conversations[session_id] = {
                'messages': [],
                'last_updated': datetime.now()
            }
        
        self.conversations[session_id]['messages'].append(message)
        self.conversations[session_id]['last_updated'] = datetime.now()
        
        # Keep only recent messages
        if len(self.conversations[session_id]['messages']) > self.max_turns * 2:  # *2 for user+assistant pairs
            self.conversations[session_id]['messages'] = self.conversations[session_id]['messages'][-self.max_turns * 2:]
    
    def get_conversation(self, session_id: str) -> List:
        """Get conversation history"""
        self._cleanup_expired()
        
        if session_id in self.conversations:
            return self.conversations[session_id]['messages']
        return []
    
    def _cleanup_expired(self):
        """Remove expired conversations"""
        now = datetime.now()
        expired_sessions = []
        
        for session_id, conv in self.conversations.items():
            if now - conv['last_updated'] > timedelta(minutes=self.expire_minutes):
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.conversations[session_id]


class AgenticRAGService:
    """
    Agentic RAG system that can decide when to use retrieval, web search, or respond directly
    Based on the LangGraph tutorial pattern with conversation memory
    """
    
    def __init__(self):
        # Initialize the LLM service
        try:
            self.llm_service = LLMService()
            self.chat_model_available = True
            logger.info("✅ AgenticRAGService initialized successfully with LLM service")
        except Exception as e:
            logger.warning(f"⚠️ Could not initialize LLM service: {e}")
            print(f"Warning: Could not initialize LLM service: {e}")
            self.llm_service = None
            self.chat_model_available = False
        
        # Initialize conversation memory
        self.memory = ConversationMemory()
        
        # Prompts
        self.grade_prompt = (
            "You are a grader assessing relevance of a retrieved document to a user question. \\n "
            "Here is the retrieved document: \\n\\n {context} \\n\\n"
            "Here is the user question: {question} \\n"
            "If the document contains keyword(s) or semantic meaning related to the user question, grade it as relevant. \\n"
            "Give a binary score 'yes' or 'no' score to indicate whether the document is relevant to the question."
        )
        
        self.rewrite_prompt = (
            "Look at the input and try to reason about the underlying semantic intent / meaning.\\n"
            "Here is the initial question:"
            "\\n ------- \\n"
            "{question}"
            "\\n ------- \\n"
            "Formulate an improved question:"
        )
        
        self.generate_prompt = (
            "You are an assistant for question-answering tasks. "
            "Use the following pieces of retrieved context to answer the question. "
            "If you don't know the answer, just say that you don't know. "
            "Use three sentences maximum and keep the answer concise.\\n"
            "Question: {question} \\n"
            "Context: {context}"
        )
    
    def create_workflow(self, content_ids: List[int] = None) -> StateGraph:
        """
        Create the agentic RAG workflow graph
        
        Args:
            content_ids: List of content IDs to search within
        """
        # Get available tools
        tools = get_available_tools(content_ids)
        
        # Create workflow
        workflow = StateGraph(MessagesState)
        
        # Define nodes
        workflow.add_node("generate_query_or_respond", self._generate_query_or_respond_node(tools))
        workflow.add_node("retrieve", ToolNode(tools))
        workflow.add_node("rewrite_question", self._rewrite_question_node)
        workflow.add_node("generate_answer", self._generate_answer_node)
        workflow.add_node("web_search", self._web_search_node)
        
        # Define edges
        workflow.add_edge(START, "generate_query_or_respond")
        
        # Decide whether to retrieve or respond directly
        workflow.add_conditional_edges(
            "generate_query_or_respond",
            tools_condition,
            {
                "tools": "retrieve",  # If tools are called, go to retrieve
                END: END,            # Otherwise, end (direct response)
            },
        )
        
        # After retrieval, grade documents
        workflow.add_conditional_edges(
            "retrieve",
            self._grade_documents_edge,
        )
        
        # Connect other edges
        workflow.add_edge("generate_answer", END)
        workflow.add_edge("rewrite_question", "generate_query_or_respond")
        workflow.add_edge("web_search", END)
        
        return workflow.compile(checkpointer=None, interrupt_before=None, interrupt_after=None, debug=False)
    
    def _generate_query_or_respond_node(self, tools):
        """
        Create the generate_query_or_respond node
        Decides whether to use tools or respond directly with conversational context awareness
        """
        def generate_query_or_respond(state: MessagesState):
            """
            Call the model to generate a response based on the current state.
            The model will decide to use tools or respond directly, with query optimization for conversational context.
            """
            if not self.chat_model_available:
                # Mock response for testing
                return {"messages": [AIMessage(content="I need a working LLM service to respond.")]}
            
            try:
                # Get conversation history and current query
                messages = state["messages"]
                current_query = messages[-1].content
                
                # Optimize query based on conversation context
                optimized_query = self._optimize_query_with_context(messages, current_query)
                
                # Check if we've already attempted retrieval (coming from rewrite_question)
                has_tool_messages = any(isinstance(msg, ToolMessage) for msg in messages)
                
                # Enhanced decision logic: check if query needs retrieval context
                needs_context = self._needs_retrieval_context(optimized_query, current_query)
                
                if needs_context and tools and not has_tool_messages:
                    # First attempt: Use the optimized query for tool retrieval
                    tool_call = {
                        'name': 'retrieve_content',
                        'args': {'query': optimized_query},
                        'id': 'call_1'
                    }
                    
                    ai_msg = AIMessage(
                        content=f"I'll search for relevant information about: {optimized_query}",
                        tool_calls=[tool_call]
                    )
                    return {"messages": [ai_msg]}
                elif has_tool_messages or needs_context:
                    # We've tried RAG already, or we need context - use web search
                    web_search_result = self._web_search_node(state)
                    return web_search_result
                else:
                    # Direct response using LLM service with conversation context
                    context_chunks = self._build_context_from_conversation(messages[:-1])  # Exclude current message
                    answer = self.llm_service.chat_with_context(current_query, context_chunks)
                    return {"messages": [AIMessage(content=answer)]}
                
            except Exception as e:
                return {"messages": [AIMessage(content=f"Error generating response: {str(e)}")]}
        
        return generate_query_or_respond
    
    def _grade_documents_edge(
        self, 
        state: MessagesState
    ) -> Literal["generate_answer", "rewrite_question", "web_search"]:
        """
        Determine whether the retrieved documents are relevant to the question.
        Routes to: generate_answer (good RAG), rewrite_question (retry RAG), or web_search (fallback)
        """
        try:
            # Get the question and retrieved context
            question = state["messages"][0].content
            last_message = state["messages"][-1]
            
            # Extract content from tool message
            if isinstance(last_message, ToolMessage):
                context = last_message.content
            else:
                context = "No context retrieved"
            
            # Check if we have any RAG content at all
            if not context or context == "No context retrieved" or "Error:" in context:
                # No RAG content available, use web search
                return "web_search"
            
            if not self.chat_model_available:
                # If no LLM, still try to generate answer from RAG if we have content
                return "generate_answer" if context else "web_search"
            
            # Grade the documents using LLM service
            prompt = self.grade_prompt.format(question=question, context=context)
            
            # Use LLM service to get binary score
            try:
                response = self.llm_service.chat_with_context(
                    message=prompt + "\nRespond with only 'yes' or 'no'.",
                    context_chunks=[]
                )
                score = response.strip().lower()
            except Exception:
                score = "yes"  # Default to yes if grading fails
            
            if score.lower() == "yes":
                return "generate_answer"  # Good RAG content
            else:
                # Check if we already tried rewriting (avoid infinite loops)
                rewrite_attempts = sum(1 for msg in state["messages"] if isinstance(msg, HumanMessage) and msg != state["messages"][0])
                if rewrite_attempts >= 2:  # Max 2 rewrite attempts
                    return "web_search"  # Give up on RAG, use web search
                else:
                    return "rewrite_question"  # Try to improve the question
                
        except Exception as e:
            print(f"Error grading documents: {e}")
            # On error, try web search as fallback
            return "web_search"
    
    def _rewrite_question_node(self, state: MessagesState):
        """Rewrite the original user question for better retrieval"""
        try:
            messages = state["messages"]
            question = messages[0].content
            
            if not self.chat_model_available:
                # Return original question if no LLM service
                return {"messages": [HumanMessage(content=question)]}
            
            prompt = self.rewrite_prompt.format(question=question)
            response = self.llm_service.chat_with_context(
                message=prompt,
                context_chunks=[]
            )
            
            return {"messages": [HumanMessage(content=response)]}
            
        except Exception as e:
            print(f"Error rewriting question: {e}")
            # Return original question on error
            return {"messages": [HumanMessage(content=state["messages"][0].content)]}
    
    def _generate_answer_node(self, state: MessagesState):
        """Generate a final answer based on the question and retrieved context"""
        try:
            # Get question and context
            question = state["messages"][0].content
            
            # Find the most recent tool message (retrieved content)
            context = ""
            for msg in reversed(state["messages"]):
                if isinstance(msg, ToolMessage):
                    context = msg.content
                    break
            
            if not self.chat_model_available:
                return {"messages": [AIMessage(content="I need a working LLM service to generate answers.")]}
            
            # Convert context to proper format for LLM service
            context_chunks = []
            if context:
                context_chunks = [{
                    'content_id': 'retrieved',
                    'chunk_index': 0,
                    'chunk_text': context
                }]
            
            response = self.llm_service.chat_with_context(
                message=question,
                context_chunks=context_chunks
            )
            
            return {"messages": [AIMessage(content=response)]}
            
        except Exception as e:
            return {"messages": [AIMessage(content=f"Error generating answer: {str(e)}")]}
    
    def _web_search_node(self, state: MessagesState):
        """Perform web search when RAG content is insufficient"""
        try:
            # Get the current query (last human message)
            messages = state["messages"]
            current_query = None
            
            # Find the most recent human message (the actual query)
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    current_query = msg.content
                    break
            
            if not current_query:
                current_query = messages[0].content  # Fallback to first message
            
            # Use query optimization for better web search
            optimized_query = self._optimize_query_with_context(messages, current_query)
            search_query = optimized_query if optimized_query != current_query else current_query
            
            if not self.chat_model_available:
                return {"messages": [AIMessage(content="I need a working LLM service for web search.")]}
            
            # Perform web search using LLM service
            search_result = self.llm_service.web_search_and_answer(
                query=search_query,
                model=None,  # Use default model
                provider=None  # Use default provider
            )
            
            # Format response with sources
            response = search_result.get('answer', 'No answer found')
            
            if search_result.get('sources'):
                response += "\n\n**Web Sources:**\n"
                for i, source in enumerate(search_result['sources'], 1):
                    response += f"{i}. [{source.get('title', 'Unknown Title')}]({source.get('url', '#')})\n"
            
            return {"messages": [AIMessage(content=response)]}
            
        except Exception as e:
            return {"messages": [AIMessage(content=f"Error in web search: {str(e)}")]}
    
    def process_query(
        self, 
        query: str, 
        content_ids: List[int] = None,
        model: Optional[str] = None,
        provider: Optional[str] = None,
        stream_logs: bool = False,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a query using the agentic RAG system with conversation memory
        
        Args:
            query: The user's question
            content_ids: List of content IDs to search within
            model: Specific model to use (optional)
            provider: Specific provider to use (optional)
            stream_logs: Whether to print streaming logs (optional)
            session_id: Conversation session ID for memory (optional)
            
        Returns:
            Dictionary containing the response and metadata
        """
        try:
            # Generate session ID if not provided
            if session_id is None:
                session_id = str(uuid.uuid4())
            
            # Get conversation history
            conversation_history = self.memory.get_conversation(session_id)
            
            # Create workflow for this query
            workflow = self.create_workflow(content_ids)
            
            # Build initial state with conversation history + new query
            all_messages = conversation_history + [HumanMessage(content=query)]
            initial_state = {
                "messages": all_messages
            }
            
            # Process the query through the workflow with streaming
            if stream_logs:
                final_state = self._process_with_streaming(workflow, initial_state)
            else:
                # Add recursion limit to prevent infinite loops
                config = {"recursion_limit": 10}
                final_state = workflow.invoke(initial_state, config=config)
            
            # Extract the final response
            last_message = final_state["messages"][-1]
            
            # Store conversation in memory (user query + assistant response)
            self.memory.add_message(session_id, HumanMessage(content=query))
            self.memory.add_message(session_id, last_message)
            
            return {
                "answer": last_message.content,
                "session_id": session_id,
                "message_history": [
                    {
                        "role": msg.type if hasattr(msg, 'type') else 'unknown',
                        "content": msg.content
                    }
                    for msg in final_state["messages"]
                ],
                "tools_used": self._extract_tools_used(final_state["messages"]),
                "conversation_length": len(self.memory.get_conversation(session_id)),
                "success": True
            }
            
        except Exception as e:
            return {
                "answer": f"Error in agentic RAG processing: {str(e)}",
                "message_history": [],
                "tools_used": [],
                "success": False
            }
    
    def _optimize_query_with_context(self, messages: List, current_query: str) -> str:
        """
        Optimize the current query based on conversation history to create better search terms.
        
        This addresses the issue where follow-up questions like "disadvantages" need to be 
        understood in context (e.g., "disadvantages of LLM" instead of just "disadvantages").
        """
        try:
            # Extract conversation context from previous messages
            context_topics = self._extract_context_topics(messages)
            
            # Check if current query is incomplete/needs context
            incomplete_query_patterns = [
                'advantages', 'disadvantages', 'benefits', 'drawbacks', 'pros', 'cons', 
                'features', 'characteristics', 'uses', 'applications', 'examples',
                'types', 'kinds', 'categories', 'differences', 'comparison',
                'how', 'why', 'what about', 'and', 'also', 'more', 'other'
            ]
            
            # Simple heuristic: if query is short and contains incomplete patterns, enhance it
            query_lower = current_query.lower()
            is_incomplete = (
                len(current_query.split()) <= 3 or  # Very short queries
                any(pattern in query_lower for pattern in incomplete_query_patterns)
            )
            
            if is_incomplete and context_topics:
                # Fallback: simple keyword combination (more reliable than LLM for now)
                primary_topic = context_topics[0] if context_topics else ""
                if primary_topic:
                    return f"{current_query} of {primary_topic}"
                
                # Use LLM to create contextual query as secondary option
                if self.chat_model_available:
                    context_prompt = f"""
                    Based on the conversation history about: {', '.join(context_topics[:3])}
                    
                    The user just asked: "{current_query}"
                    
                    Create a complete, specific search query that captures both the conversation context and the current question.
                    
                    Examples:
                    - If context is "machine learning" and query is "disadvantages", return "disadvantages of machine learning"
                    - If context is "neural networks" and query is "types", return "types of neural networks"
                    
                    Return only the optimized search query, nothing else.
                    """
                    
                    try:
                        optimized = self.llm_service.chat_with_context(
                            message=context_prompt,
                            context_chunks=[]
                        )
                        # Clean up the response
                        optimized = optimized.strip().strip('"').strip("'")
                        if len(optimized) > 10 and len(optimized) < 200 and primary_topic in optimized.lower():  # More validation
                            return optimized
                    except Exception as e:
                        logger.warning(f"Failed to optimize query with LLM: {e}")
            
            return current_query
            
        except Exception as e:
            logger.warning(f"Query optimization failed: {e}")
            return current_query
    
    def _extract_context_topics(self, messages: List) -> List[str]:
        """
        Extract main topics from conversation history for context.
        """
        topics = []
        
        try:
            # Look for key terms in recent messages (last 6 messages or so)
            recent_messages = messages[-6:] if len(messages) > 6 else messages
            
            for msg in recent_messages:
                if hasattr(msg, 'content') and isinstance(msg.content, str):
                    content = msg.content.lower()
                    
                    # Extract potential topics using simple keyword matching
                    tech_keywords = [
                        'machine learning', 'artificial intelligence', 'neural networks', 
                        'deep learning', 'llm', 'language model', 'ai', 'ml', 'nlp',
                        'transformers', 'gpt', 'bert', 'python', 'javascript', 'react',
                        'nodejs', 'database', 'sql', 'api', 'cloud computing', 'aws',
                        'docker', 'kubernetes', 'blockchain', 'cryptocurrency'
                    ]
                    
                    for keyword in tech_keywords:
                        if keyword in content and keyword not in topics:
                            topics.append(keyword)
                            
                    # Also extract capitalized words that might be topics
                    words = msg.content.split()
                    for word in words:
                        if (len(word) > 3 and word[0].isupper() and 
                            word.lower() not in ['what', 'when', 'where', 'why', 'how'] and
                            word not in topics):
                            topics.append(word.lower())
            
            return topics[:5]  # Return top 5 topics
            
        except Exception as e:
            logger.warning(f"Failed to extract context topics: {e}")
            return []
    
    def _needs_retrieval_context(self, optimized_query: str, original_query: str) -> bool:
        """
        Determine if the query needs retrieval from content database.
        
        Enhanced logic that considers both original and optimized queries.
        """
        # Combine both queries for analysis
        combined_query = f"{original_query} {optimized_query}".lower()
        
        # Patterns that typically need retrieval
        retrieval_patterns = [
            'what', 'who', 'when', 'where', 'why', 'how', 'explain', 'describe', 
            'tell me about', 'define', 'definition', 'meaning', 'concept',
            'advantages', 'disadvantages', 'benefits', 'drawbacks', 'pros', 'cons',
            'types', 'kinds', 'categories', 'examples', 'applications', 'uses',
            'features', 'characteristics', 'properties', 'differences', 'comparison',
            'learn', 'understand', 'know about', 'information about'
        ]
        
        # Simple conversational patterns that usually don't need retrieval
        simple_patterns = [
            'hello', 'hi', 'thanks', 'thank you', 'okay', 'ok', 'yes', 'no',
            'great', 'good', 'nice', 'awesome', 'bye', 'goodbye'
        ]
        
        # Check for simple patterns first (with word boundaries)
        for pattern in simple_patterns:
            if re.search(rf"\b{pattern}\b", combined_query):
                return False
            
        # Check for retrieval patterns
        for pattern in retrieval_patterns:
            if re.search(rf"\b{pattern}\b", combined_query):
                return True
            
        # If query is reasonably long and complex, likely needs retrieval
        if len(optimized_query.split()) >= 3:
            return True
            
        return False
    
    def _build_context_from_conversation(self, messages: List) -> List[Dict[str, Any]]:
        """
        Build context chunks from conversation history for direct responses.
        """
        context_chunks = []
        
        try:
            # Get recent AI responses that might contain useful context
            recent_responses = []
            for msg in messages[-8:]:  # Last 8 messages
                if isinstance(msg, AIMessage) and len(msg.content) > 50:
                    recent_responses.append(msg.content)
            
            # Convert to context chunk format
            for i, response in enumerate(recent_responses[-3:]):  # Last 3 substantial responses
                context_chunks.append({
                    'content_id': f'conversation_{i}',
                    'chunk_index': i,
                    'chunk_text': response[:500]  # Limit length
                })
            
            return context_chunks
            
        except Exception as e:
            logger.warning(f"Failed to build conversation context: {e}")
            return []
    
    def _extract_tools_used(self, messages) -> List[str]:
        """Extract the list of tools that were used during processing"""
        tools_used = []
        
        for message in messages:
            if hasattr(message, 'tool_calls') and message.tool_calls:
                for tool_call in message.tool_calls:
                    if 'name' in tool_call:
                        tools_used.append(tool_call['name'])
                    elif hasattr(tool_call, 'name'):
                        tools_used.append(tool_call.name)
        
        return list(set(tools_used))  # Remove duplicates
    
    def _process_with_streaming(self, workflow, initial_state) -> Dict[str, Any]:
        """Process workflow with streaming logs like LangGraph tutorial"""
        final_state = None
        
        # Configure logger for this session
        logger = logging.getLogger(__name__)
        
        def stream_print(msg):
            """Print and immediately flush to ensure terminal output"""
            print(msg)
            sys.stdout.flush()
            logger.info(msg)
        
        stream_print(f"\n🚀 Starting Agentic RAG Workflow...")
        stream_print(f"📝 Query: {initial_state['messages'][0].content}")
        stream_print("=" * 80)
        
        try:
            # Stream through the workflow
            for chunk in workflow.stream(initial_state):
                for node_name, state_update in chunk.items():
                    stream_print(f"\nUpdate from node {node_name}")
                    stream_print("=" * 50)
                    
                    # Get the latest message
                    if "messages" in state_update and state_update["messages"]:
                        latest_msg = state_update["messages"][-1]
                        
                        # Pretty print based on message type
                        if hasattr(latest_msg, 'type'):
                            msg_type = latest_msg.type.title()
                        else:
                            msg_type = type(latest_msg).__name__
                            
                        stream_print(f"{msg_type} Message")
                        stream_print("=" * 35)
                        
                        # Handle different message types
                        if hasattr(latest_msg, 'tool_calls') and latest_msg.tool_calls:
                            stream_print("Tool Calls:")
                            for tool_call in latest_msg.tool_calls:
                                if isinstance(tool_call, dict):
                                    tool_name = tool_call.get('name', 'unknown')
                                    tool_args = tool_call.get('args', {})
                                    tool_id = tool_call.get('id', 'unknown')
                                else:
                                    tool_name = getattr(tool_call, 'name', 'unknown')
                                    tool_args = getattr(tool_call, 'args', {})
                                    tool_id = getattr(tool_call, 'id', 'unknown')
                                
                                stream_print(f"  {tool_name} ({tool_id})")
                                stream_print(f" Call ID: {tool_id}")
                                stream_print(f"  Args:")
                                for key, value in tool_args.items():
                                    stream_print(f"    {key}: {value}")
                        elif hasattr(latest_msg, 'name'):
                            # Tool message
                            stream_print(f"Name: {latest_msg.name}")
                            stream_print(f"\n{latest_msg.content[:500]}..." if len(latest_msg.content) > 500 else f"\n{latest_msg.content}")
                        else:
                            # Regular message
                            stream_print(f"\n{latest_msg.content[:500]}..." if len(latest_msg.content) > 500 else f"\n{latest_msg.content}")
                        
                        # Update final state
                        final_state = {"messages": state_update["messages"]}
                        
            stream_print("\n" + "=" * 80)
            stream_print("✅ Workflow completed successfully!")
            
            return final_state or initial_state
            
        except Exception as e:
            stream_print(f"\n❌ Workflow error: {e}")
            stream_print("=" * 80)
            return initial_state
