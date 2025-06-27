@echo off
echo ========================================
echo Customer Churn Dashboard Setup
echo ========================================
echo.

echo Installing Node.js dependencies...
npm install
if %errorlevel% neq 0 (
    echo Error: Failed to install Node.js dependencies
    pause
    exit /b 1
)

echo.
echo Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo Error: Failed to install Python dependencies
    pause
    exit /b 1
)

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Set your OpenAI API key:
echo    set OPENAI_API_KEY=your-api-key-here
echo.
echo 2. Start the backend server:
echo    python api.py
echo.
echo 3. In a new terminal, start the frontend:
echo    npm run dev
echo.
echo 4. Open your browser to the URL shown by Vite
echo.
pause 