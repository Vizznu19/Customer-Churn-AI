# Chatbot Setup Instructions

## OpenAI API Key Setup

To use the AI chatbot features, you need to set up your OpenAI API key:

### Option 1: Environment Variable (Recommended)
Set the environment variable in your terminal:

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY = "your-actual-openai-api-key-here"
```

**Windows (Command Prompt):**
```cmd
set OPENAI_API_KEY=your-actual-openai-api-key-here
```

**Linux/Mac:**
```bash
export OPENAI_API_KEY=your-actual-openai-api-key-here
```

### Option 2: .env File
Create a `.env` file in the project root with:
```
OPENAI_API_KEY=your-actual-openai-api-key-here
```

### Get Your OpenAI API Key
1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Sign in or create an account
3. Click "Create new secret key"
4. Copy the key and use it in the setup above

### Test the Setup
1. Start the Flask backend: `python api.py`
2. Start the React frontend: `npm run dev`
3. Open the chatbot and try asking "Why are customers churning?"

## Features Working
- ✅ Customer-specific analysis (e.g., "Analyze customer ID 1")
- ✅ General churn questions (requires API key)
- ✅ Quick action prompts
- ✅ Retention strategies and risk factors 