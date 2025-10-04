#!/usr/bin/env python3
"""
Direct streaming demo that shows logs immediately in the terminal
This bypasses the API and calls the service directly
"""

import os
import sys
sys.path.append('.')

from app.services.agentic_rag_service import AgenticRAGService
from langchain_core.messages import HumanMessage

def main():
    """Run streaming demo directly"""
    
    print("🎬 DIRECT AGENTIC RAG STREAMING DEMO")
    print("=" * 70)
    print("This runs the workflow directly and shows streaming logs")
    print("=" * 70)
    
    try:
        # Initialize service
        rag_service = AgenticRAGService()
        
        # Create workflow 
        workflow = rag_service.create_workflow(content_ids=None)
        
        # Test queries
        queries = [
            "What does Lilian Weng say about types of reward hacking?",
            "Explain the main types of machine learning algorithms",
            "How does reinforcement learning work?"
        ]
        
        for i, query in enumerate(queries, 1):
            print(f"\n{'='*70}")
            print(f"🎯 QUERY {i}/{len(queries)}: {query}")
            print(f"{'='*70}")
            
            # Create initial state
            initial_state = {
                "messages": [HumanMessage(content=query)]
            }
            
            print("🚀 Starting workflow stream...")
            print("-" * 50)
            
            # Stream the workflow
            final_state = None
            for chunk_num, chunk in enumerate(workflow.stream(initial_state), 1):
                print(f"\n📦 Chunk {chunk_num}")
                print("=" * 30)
                
                for node_name, state_update in chunk.items():
                    print(f"\n🔄 Update from node: {node_name}")
                    print("=" * 40)
                    
                    if "messages" in state_update and state_update["messages"]:
                        latest_msg = state_update["messages"][-1]
                        
                        # Determine message type
                        if hasattr(latest_msg, 'type'):
                            msg_type = latest_msg.type.title()
                        else:
                            msg_type = type(latest_msg).__name__
                        
                        print(f"📄 {msg_type} Message")
                        print("=" * 25)
                        
                        # Handle tool calls
                        if hasattr(latest_msg, 'tool_calls') and latest_msg.tool_calls:
                            print("🔧 Tool Calls:")
                            for tool_call in latest_msg.tool_calls:
                                tool_name = getattr(tool_call, 'name', tool_call.get('name', 'unknown'))
                                tool_args = getattr(tool_call, 'args', tool_call.get('args', {}))
                                tool_id = getattr(tool_call, 'id', tool_call.get('id', 'unknown'))
                                
                                print(f"  📞 {tool_name} ({tool_id})")
                                print(f"     Call ID: {tool_id}")
                                print(f"     Args:")
                                for key, value in tool_args.items():
                                    print(f"       {key}: {value}")
                        
                        # Handle tool messages
                        elif hasattr(latest_msg, 'name'):
                            print(f"🛠️  Tool: {latest_msg.name}")
                            content = latest_msg.content
                            if len(content) > 300:
                                print(f"\n{content[:300]}...")
                            else:
                                print(f"\n{content}")
                        
                        # Handle regular messages
                        else:
                            content = latest_msg.content
                            if len(content) > 300:
                                print(f"\n{content[:300]}...")
                            else:
                                print(f"\n{content}")
                        
                        # Update final state
                        final_state = state_update
                
                # Limit to prevent infinite loops during testing
                if chunk_num >= 10:
                    print("\n⚠️  Stopping after 10 chunks to prevent infinite loop")
                    break
            
            print(f"\n{'='*50}")
            print("✅ Workflow completed!")
            
            if final_state and "messages" in final_state:
                final_answer = final_state["messages"][-1].content
                print(f"🎯 Final Answer: {final_answer[:200]}..." if len(final_answer) > 200 else f"🎯 Final Answer: {final_answer}")
            
            print(f"{'='*50}")
            
            # Small delay between queries
            if i < len(queries):
                print("\n⏳ Waiting 3 seconds before next query...")
                import time
                time.sleep(3)
    
    except Exception as e:
        print(f"\n❌ Error in streaming demo: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
    print("\n" + "=" * 70)
    print("🎉 STREAMING DEMO COMPLETED!")
    print("=" * 70)
    print("💡 This shows real-time workflow execution")
    print("🔍 Each step is displayed as it happens")
    print("⚡ Just like the LangGraph tutorial!")
    print("=" * 70)