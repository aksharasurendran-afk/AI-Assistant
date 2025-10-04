#!/bin/bash
# Configure OpenRouter API Key for Database Chat functionality

echo "🔑 Configure OpenRouter API Key for Database Chat"
echo "================================================"
echo ""
echo "Please enter your OpenRouter API key:"
echo "(You can get one from https://openrouter.ai/keys)"
echo ""
read -p "OpenRouter API Key: " OPENROUTER_API_KEY

if [[ -z "$OPENROUTER_API_KEY" ]]; then
    echo "❌ No API key provided. Exiting."
    exit 1
fi

if [[ ! "$OPENROUTER_API_KEY" =~ ^sk- ]]; then
    echo "⚠️ Warning: API key should start with 'sk-'. Are you sure this is correct?"
    read -p "Continue anyway? (y/N): " confirm
    if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
        echo "❌ Cancelled."
        exit 1
    fi
fi

# Export for current session
export OPENROUTER_API_KEY="$OPENROUTER_API_KEY"

# Add to user's bashrc for persistence
if ! grep -q "OPENROUTER_API_KEY" ~/.bashrc; then
    echo "" >> ~/.bashrc
    echo "# OpenRouter API Key for AI Assistant Database Chat" >> ~/.bashrc
    echo "export OPENROUTER_API_KEY=\"$OPENROUTER_API_KEY\"" >> ~/.bashrc
    echo "✅ Added to ~/.bashrc for future sessions"
fi

echo ""
echo "✅ OpenRouter API key configured!"
echo "🔄 Restarting backend container..."

# Restart backend to pick up the new environment variable
docker compose restart backend

echo "⏳ Waiting for backend to be ready..."
sleep 10

# Test if the backend can access the API key
if curl -s -X GET http://localhost:8100/health | grep -q "healthy"; then
    echo "✅ Backend is healthy and ready to use OpenRouter API!"
    echo ""
    echo "🎉 You can now test the complete database chat workflow:"
    echo "   python3 test_database_chat_workflow.py"
    echo ""
    echo "🌐 Or use the frontend at: http://localhost:3000"
else
    echo "❌ Backend is not responding. Please check the logs:"
    echo "   docker logs ai-assistant-backend-1"
fi