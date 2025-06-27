# Customer Churn Dashboard with AI Chatbot

A comprehensive customer churn analysis dashboard with an AI-powered chatbot that provides insights, retention strategies, and customer-specific analysis.

## 🚀 Features

### Dashboard Features
- **Customer Analytics**: View customer data, churn probability, and risk factors
- **Interactive Charts**: Visualize customer patterns and trends
- **Customer Management**: Add, view, and analyze individual customers
- **Real-time Data**: SQLite database with 440,000+ customer records

### AI Chatbot Features
- **Floating Chat Interface**: Bottom-right chat bubble for easy access
- **AI-Powered Analysis**: OpenAI GPT-3.5 integration for intelligent insights
- **Quick Action Prompts**: Predefined questions for instant insights
- **Customer-Specific Analysis**: Analyze individual customers with detailed reports
- **Retention Strategies**: Actionable recommendations for customer retention

## 🛠️ Tech Stack

### Frontend
- **React 18** with TypeScript
- **Tailwind CSS** for styling
- **shadcn/ui** components
- **React Query** for state management
- **Vite** for build tooling

### Backend
- **Flask** (Python) API server
- **SQLite** database
- **OpenAI API** for AI chatbot
- **LangChain** ready for advanced features

### AI/ML
- **OpenAI GPT-3.5-turbo** for natural language processing
- **Custom churn prediction algorithm**
- **Data-driven insights and recommendations**

## 📋 Prerequisites

- **Node.js** (v16 or higher)
- **Python** (v3.8 or higher)
- **OpenAI API Key** (for AI chatbot features)
- **Git**

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd Customer-Churn-AI
```

### 2. Frontend Setup
```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

### 3. Backend Setup
```bash
# Install Python dependencies
pip install flask flask-cors pandas numpy openai python-dotenv

# Set OpenAI API key (Windows PowerShell)
$env:OPENAI_API_KEY = "your-openai-api-key-here"

# Start Flask server
python api.py
```

### 4. Database Setup
The SQLite database (`customer_churn.db`) is already included with 440,000+ customer records.

## 🔧 Configuration

### OpenAI API Key Setup

#### Option 1: Environment Variable (Recommended)
```bash
# Windows PowerShell
$env:OPENAI_API_KEY = "your-openai-api-key-here"

# Windows Command Prompt
set OPENAI_API_KEY=your-openai-api-key-here

# Linux/Mac
export OPENAI_API_KEY=your-openai-api-key-here
```

#### Option 2: .env File
Create a `.env` file in the project root:
```
OPENAI_API_KEY=your-openai-api-key-here
```

### Get Your OpenAI API Key
1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Sign in or create an account
3. Click "Create new secret key"
4. Copy the key and use it in the setup above

## 🎯 Usage

### Dashboard Access
1. Open your browser to `http://localhost:5173` (or the port shown by Vite)
2. Navigate through the dashboard to view customer analytics
3. Use the search functionality to find specific customers

### AI Chatbot Usage
1. Click the chat bubble in the bottom-right corner
2. Use quick action prompts for instant insights:
   - "Why are customers churning?"
   - "What are the top risk factors?"
   - "How can we retain high-value customers?"
   - "Analyze customer ID [number]"
3. Type custom questions for personalized insights

### Customer Analysis
- Search for customers by ID
- View detailed churn probability and risk factors
- Get personalized retention strategies
- Analyze usage patterns and support history

## 📊 API Endpoints

### Customer Endpoints
- `GET /api/customer/<id>` - Get customer details
- `POST /api/customers` - Add new customer
- `DELETE /api/customer/<id>` - Delete customer
- `GET /api/customer/suggestions` - Search customers
- `GET /api/customers/count` - Get total customer count

### AI Chatbot Endpoints
- `POST /api/chatbot` - Send message to AI chatbot
- `GET /api/customers/sample` - Get sample customer IDs

## 🏗️ Project Structure

```
Customer-Churn-AI/
├── api.py                 # Flask backend server
├── customer_churn.db      # SQLite database
├── src/
│   ├── components/
│   │   ├── Chatbot.tsx    # AI chatbot component
│   │   ├── CustomerDetails.tsx
│   │   └── ui/           # shadcn/ui components
│   ├── services/
│   │   ├── chatbotService.ts
│   │   └── customerService.ts
│   ├── pages/
│   │   ├── Dashboard.tsx
│   │   └── Landing.tsx
│   └── App.tsx
├── package.json
└── README.md
```

## 🔍 Features in Detail

### AI Chatbot Capabilities
- **General Analysis**: Ask about churn patterns, risk factors, and retention strategies
- **Customer-Specific**: Analyze individual customers with detailed insights
- **Data-Driven**: Uses your actual customer database for context
- **Actionable Insights**: Provides practical recommendations for retention

### Dashboard Analytics
- **Churn Probability**: Calculated based on usage patterns, tenure, and support history
- **Risk Factors**: Identifies key factors contributing to churn risk
- **Retention Strategies**: Personalized recommendations for each customer
- **Visual Analytics**: Charts and graphs for data visualization

## 🚨 Troubleshooting

### Common Issues

1. **"OpenAI API key not configured"**
   - Ensure the environment variable is set correctly
   - Restart the Flask server after setting the key
   - Check that the API key is valid and has sufficient credits

2. **"Customer ID not found"**
   - Use the sample customer IDs from the quick prompts
   - Check the database for valid customer IDs

3. **Flask server not starting**
   - Ensure all Python dependencies are installed
   - Check that port 5000 is not in use
   - Verify the database file exists

4. **Frontend not loading**
   - Ensure Node.js dependencies are installed
   - Check that the backend is running on port 5000
   - Verify the Vite development server is running

### Getting Help
- Check the browser console for frontend errors
- Check the Flask server logs for backend errors
- Verify all environment variables are set correctly

## 📈 Future Enhancements

- **Advanced Analytics**: More sophisticated churn prediction models
- **Real-time Notifications**: Alert system for high-risk customers
- **Integration**: Connect with CRM systems and marketing platforms
- **Advanced AI**: Implement LangChain for more complex analysis chains
- **Mobile App**: React Native version for mobile access

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- OpenAI for providing the GPT API
- shadcn/ui for the beautiful component library
- The open-source community for various tools and libraries

---

**Happy analyzing! 🎉**
