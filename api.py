from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import numpy as np
import sqlite3
from contextlib import contextmanager
import os
import logging
from dotenv import load_dotenv
import openai
import re
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain.chains import RetrievalQA

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

DATABASE = 'customer_churn.db'

# Set your OpenAI API key (ensure this is set in your environment)
openai.api_key = os.getenv("OPENAI_API_KEY")

# Initialize ChromaDB for customer embeddings
chroma_client = None
customer_collection = None

def init_db():
    try:
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            
            # First create table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    CustomerID TEXT PRIMARY KEY,
                    Age INTEGER,
                    Gender TEXT,
                    Tenure INTEGER,
                    "Usage Frequency" INTEGER,
                    "Support Calls" INTEGER,
                    "Payment Delay" INTEGER,
                    "Subscription Type" TEXT,
                    "Contract Length" TEXT,
                    "Total Spend" REAL,
                    "Last Interaction" INTEGER,
                    Churn INTEGER
                )
            """)
            
            # Check if PaymentMethod column exists
            cursor.execute("PRAGMA table_info(customers)")
            columns = [column[1] for column in cursor.fetchall()]
            
            # Add PaymentMethod column if it doesn't exist
            if 'PaymentMethod' not in columns:
                cursor.execute("""
                    ALTER TABLE customers
                    ADD COLUMN PaymentMethod TEXT DEFAULT 'Electronic check'
                """)
                logger.info("Added PaymentMethod column to existing table")
            
            conn.commit()
            logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        raise

# Initialize database on startup
init_db()

@contextmanager
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def dict_factory(cursor, row):
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}

def preprocess_customer(data):
    data = data.copy()
    # Convert gender to numeric
    if 'Gender' in data:
        data['Gender'] = 1 if str(data['Gender']).lower() == 'female' else 0
    
    # Convert subscription type to numeric
    if 'Subscription Type' in data:
        subscription_map = {'Basic': 0, 'Standard': 1, 'Premium': 2}
        data['Subscription Type'] = subscription_map.get(str(data['Subscription Type']), 0)
    
    # Convert contract length to numeric
    if 'Contract Length' in data:
        contract_map = {'Monthly': 0, 'Quarterly': 1, 'Annual': 2}
        data['Contract Length'] = contract_map.get(str(data['Contract Length']), 0)
    
    return data

def predict_churn(customer_data):
    probability = 0
    factors = {}
    
    # Usage Frequency Impact
    if customer_data['Usage Frequency'] < 5:
        probability += 15
        factors['Usage Frequency Impact'] = 50
    elif customer_data['Usage Frequency'] < 10:
        probability += 10
        factors['Usage Frequency Impact'] = 30
    
    # Contract Type Risk
    if customer_data['Contract Length'] == 'Monthly':
        probability += 20
        factors['Contract Type Risk'] = 40
    elif customer_data['Contract Length'] == 'Quarterly':
        probability += 10
        factors['Contract Type Risk'] = 25
    
    # Payment Method Risk
    if customer_data['Payment Delay'] > 0:
        probability += 15
        factors['Payment Method Risk'] = 30
    
    # Tenure Risk
    if customer_data['Tenure'] < 6:
        probability += 15
        factors['Tenure Risk'] = 25
    elif customer_data['Tenure'] < 12:
        probability += 10
        factors['Tenure Risk'] = 15
    
    # Financial Impact
    monthly_spend = customer_data['Total Spend'] / max(customer_data['Tenure'], 1)
    if monthly_spend > 100:
        probability += 10
        factors['Financial Impact'] = 25
    
    # Support Ticket Volume
    if customer_data['Support Calls'] > 3:
        probability += 20
        factors['Support Ticket Volume'] = 15
        factors['High Support Calls'] = 20
    elif customer_data['Support Calls'] > 1:
        probability += 10
        factors['Support Ticket Volume'] = 10
    
    # Last Interaction Impact
    if customer_data['Last Interaction'] > 30:
        probability += 25
        factors['Recent Inactivity'] = 25
    
    # Usage Level Impact
    if customer_data['Usage Frequency'] < 3:
        factors['Low Usage'] = 15
    
    # Contract Type Additional Impact
    if customer_data['Contract Length'] == 'Monthly':
        factors['Short Contract'] = 10
    
    # New Customer Risk
    if customer_data['Tenure'] < 3:
        factors['New Customer'] = 15
    
    probability = min(probability, 100)
    
    # Normalize factors to percentages
    total = sum(factors.values())
    if total > 0:
        factors = {k: round((v / total) * 100, 2) for k, v in factors.items()}
    
    # Sort factors by impact
    factors = dict(sorted(factors.items(), key=lambda x: x[1], reverse=True))
    
    # Generate strategy recommendations
    strategies = {
        'retention_focus': (
            "High-risk customer requires immediate intervention"
            if probability > 70 else
            "Moderate risk - implement preventive measures"
            if probability > 40 else
            "Low risk - maintain current engagement level"
        ),
        'engagement_strategy': "Increase touchpoints and personalized communication based on usage patterns",
        'pricing_optimization': (
            "Consider offering loyalty discounts or value-added services"
            if monthly_spend > 70 else
            "Opportunity for service upgrades and cross-selling"
        ),
        'service_enhancement': (
            "Focus on improving areas with low satisfaction scores"
            if customer_data['Support Calls'] > 2 else
            "Maintain current service quality"
        )
    }
    
    return probability, factors, strategies

@app.route('/api/customer/suggestions', methods=['GET'])
def get_customer_suggestions():
    query = request.args.get('query', '')
    if not query:
        return jsonify([])
    
    try:
        # Try to convert query to float for exact match
        query_float = float(query)
        search_pattern = str(query_float)
    except ValueError:
        # If not a number, use as-is
        search_pattern = query
    
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.row_factory = dict_factory
        cursor.execute("""
            SELECT CustomerID, Age, Gender, Tenure, "Usage Frequency", 
                   "Support Calls", "Payment Delay", "Subscription Type",
                   "Contract Length", "Total Spend", "Last Interaction", Churn
            FROM customers 
            WHERE CAST(CustomerID AS TEXT) LIKE ? || '%'
            LIMIT 10
        """, (search_pattern,))
        customers = cursor.fetchall()
        
        suggestions = []
        for customer in customers:
            risk, _, _ = predict_churn(customer)
            suggestions.append({
                'id': str(float(customer['CustomerID'])),
                'risk': risk
            })
        return jsonify(suggestions)

@app.route('/api/customer/<customer_id>', methods=['GET'])
def get_customer(customer_id):
    try:
        # Convert customer_id to float for comparison
        customer_id_float = float(customer_id)
        
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.row_factory = dict_factory
            cursor.execute("""
                SELECT CustomerID, Age, Gender, Tenure, "Usage Frequency", 
                       "Support Calls", "Payment Delay", "Subscription Type",
                       "Contract Length", "Total Spend", "Last Interaction", Churn,
                       PaymentMethod
                FROM customers 
                WHERE CAST(CustomerID AS FLOAT) = ?
            """, (customer_id_float,))
            customer = cursor.fetchone()
            
            if not customer:
                return jsonify({'error': 'Customer not found'}), 404
            
            processed_data = preprocess_customer(customer)
            churn_probability, churn_factors, churn_strategies = predict_churn(processed_data)
            
            customer['churn_probability'] = churn_probability
            customer['churn_factors'] = churn_factors
            customer['churn_strategies'] = churn_strategies
            return jsonify(customer)
    except ValueError:
        return jsonify({'error': 'Invalid customer ID format'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/customers', methods=['POST'])
def add_customer():
    try:
        logger.info("Received add customer request")
        new_customer = request.json
        logger.debug(f"Customer data received: {new_customer}")
        
        if not new_customer:
            logger.error("No customer data provided")
            return jsonify({'error': 'No customer data provided'}), 400

        # Simplified customer data validation
        required_fields = ['Age', 'Gender']
        for field in required_fields:
            if field not in new_customer:
                logger.error(f"Missing required field: {field}")
                return jsonify({'error': f'Missing required field: {field}'}), 400

        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            
            # Find first available ID
            cursor.execute("""
                WITH RECURSIVE numbers(n) AS (
                    SELECT 1
                    UNION ALL
                    SELECT n + 1 FROM numbers WHERE n < (SELECT MAX(CAST(CustomerID AS INTEGER)) FROM customers)
                )
                SELECT n FROM numbers
                WHERE n NOT IN (SELECT CAST(CustomerID AS INTEGER) FROM customers)
                LIMIT 1
            """)
            result = cursor.fetchone()
            next_id = str(result[0] if result else 1)
            
            # If no gaps found, use max + 1
            if not result:
                cursor.execute("SELECT MAX(CAST(CustomerID AS INTEGER)) FROM customers")
                result = cursor.fetchone()
                next_id = str(1 if result[0] is None else result[0] + 1)
            
            # Prepare customer data with defaults
            customer_data = {
                'CustomerID': next_id,
                'Age': int(new_customer.get('Age', 0)),
                'Gender': new_customer.get('Gender', 'Male'),
                'Tenure': int(new_customer.get('Tenure', 1)),
                'Usage Frequency': int(new_customer.get('Usage Frequency', 1)),
                'Support Calls': int(new_customer.get('Support Calls', 0)),
                'Payment Delay': 0,
                'Subscription Type': new_customer.get('Subscription Type', 'Basic'),
                'Contract Length': new_customer.get('Contract Length', 'Monthly'),
                'Total Spend': float(new_customer.get('Total Spend', 0)),
                'Last Interaction': 0,
                'Churn': 0,
                'PaymentMethod': new_customer.get('PaymentMethod', 'Electronic check')
            }
            
            # Insert new customer
            cursor.execute("""
                INSERT INTO customers (
                    CustomerID, Age, Gender, Tenure, "Usage Frequency",
                    "Support Calls", "Payment Delay", "Subscription Type",
                    "Contract Length", "Total Spend", "Last Interaction",
                    Churn, PaymentMethod
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                customer_data['CustomerID'], customer_data['Age'],
                customer_data['Gender'], customer_data['Tenure'],
                customer_data['Usage Frequency'], customer_data['Support Calls'],
                customer_data['Payment Delay'], customer_data['Subscription Type'],
                customer_data['Contract Length'], customer_data['Total Spend'],
                customer_data['Last Interaction'], customer_data['Churn'],
                customer_data['PaymentMethod']
            ))
            conn.commit()
            logger.info(f"Customer added successfully with ID: {next_id}")
            return jsonify({'message': 'Customer added successfully', 'CustomerID': next_id})
            
    except sqlite3.Error as e:
        logger.error(f"Database error: {str(e)}")
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@app.route('/api/customer/<customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Check if customer exists
        cursor.execute("SELECT CustomerID FROM customers WHERE CustomerID = ?", (customer_id,))
        if not cursor.fetchone():
            return jsonify({'error': 'Customer not found'}), 404
        
        # Delete the customer
        cursor.execute("DELETE FROM customers WHERE CustomerID = ?", (customer_id,))
        conn.commit()
        
        return jsonify({'message': 'Customer deleted successfully'})

@app.route('/api/customers/count', methods=['GET'])
def get_customer_count():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM customers")
        count = cursor.fetchone()[0]
        return jsonify({'count': count})

@app.route('/api/chatbot', methods=['POST'])
def chatbot():
    data = request.get_json()
    user_message = data.get('message', '').strip()
    if not user_message:
        return jsonify({'response': "No message provided."}), 400

    def extract_customer_id(msg):
        # Matches various customer ID patterns - only numeric IDs
        patterns = [
            r'customer(?:\s*(?:id|number|#))?\s*(\d+(?:\.\d+)?)',  # customer 5, customer id 5.0, customer #5
            r'analyze\s+customer\s*(\d+(?:\.\d+)?)',  # analyze customer 5
            r'customer\s*(\d+(?:\.\d+)?)',  # customer 5
            r'(\d+(?:\.\d+)?)\s*(?:customer|client)',  # 5 customer, 5.0 client
        ]
        
        for pattern in patterns:
            match = re.search(pattern, msg.lower())
            if match:
                return match.group(1)
        return None

    def is_customer_id_query(msg):
        return extract_customer_id(msg) is not None

    if is_customer_id_query(user_message):
        customer_id = extract_customer_id(user_message)
        if not customer_id:
            return jsonify({'response': "Please specify a valid customer ID."})
        
        # Get detailed customer data and churn analysis
        try:
            with get_db_connection() as conn:
                cursor = conn.cursor()
                cursor.row_factory = dict_factory
                # Convert customer_id to float for comparison (same as dashboard)
                try:
                    customer_id_float = float(customer_id)
                except ValueError:
                    return jsonify({'response': f"Invalid customer ID format: {customer_id}. Please provide a valid number."})
                
                cursor.execute("""
                    SELECT * FROM customers WHERE CAST(CustomerID AS FLOAT) = ?
                """, (customer_id_float,))
                customer = cursor.fetchone()
                
                if not customer:
                    return jsonify({'response': f"Customer {customer_id} not found in the database."})
                
                # Calculate churn probability and factors using the same logic as dashboard
                churn_probability, risk_factors, strategies = predict_churn(customer)
                
                # Create detailed customer analysis
                analysis = f"""
## Customer {customer_id} Analysis

### Customer Profile:
- **Age**: {customer['Age']} years
- **Gender**: {customer['Gender']}
- **Tenure**: {customer['Tenure']} months
- **Usage Frequency**: {customer['Usage Frequency']} times/month
- **Support Calls**: {customer['Support Calls']}
- **Payment Delay**: {customer['Payment Delay']} days
- **Subscription Type**: {customer['Subscription Type']}
- **Contract Length**: {customer['Contract Length']}
- **Total Spend**: ${customer['Total Spend']:.2f}
- **Last Interaction**: {customer['Last Interaction']} days ago
- **Payment Method**: {customer.get('PaymentMethod', 'Not specified')}

### Churn Risk Assessment:
- **Churn Probability**: {churn_probability}%

### Risk Factors Analysis:
"""
                
                for factor, impact in risk_factors.items():
                    analysis += f"- **{factor}**: {impact}%\n"
                
                analysis += f"""
### Personalized Retention Strategy:
"""
                
                # Generate highly specific recommendations based on actual customer data
                if churn_probability > 70:
                    analysis += "**🚨 HIGH RISK CUSTOMER - IMMEDIATE ACTION REQUIRED**\n\n"
                elif churn_probability > 40:
                    analysis += "**⚠️ MODERATE RISK CUSTOMER - PREVENTIVE ACTION NEEDED**\n\n"
                else:
                    analysis += "**✅ LOW RISK CUSTOMER - MAINTAIN ENGAGEMENT**\n\n"
                
                # Specific recommendations based on customer's actual risk factors
                if 'Usage Frequency Impact' in risk_factors:
                    current_usage = customer['Usage Frequency']
                    if current_usage < 3:
                        analysis += f"**📊 Low Usage Alert**: Customer only uses the service {current_usage} times/month. This is significantly below average and indicates low engagement.\n"
                        analysis += f"- **Immediate Action**: Schedule a personalized onboarding session to demonstrate value\n"
                        analysis += f"- **Usage Goal**: Target increasing usage to at least 5-8 times/month\n"
                        analysis += f"- **Incentive**: Offer a 30-day usage challenge with rewards for increased activity\n\n"
                
                if 'Contract Type Risk' in risk_factors:
                    contract = customer['Contract Length']
                    if contract == 'Monthly':
                        analysis += f"**📅 Contract Risk**: Monthly contracts have higher churn rates. Customer is on a {contract} contract.\n"
                        analysis += f"- **Upgrade Offer**: Propose quarterly/annual contracts with 10-15% discount\n"
                        analysis += f"- **Loyalty Program**: Introduce tiered benefits for longer commitments\n"
                        analysis += f"- **Early Renewal**: Offer incentives for early contract renewal\n\n"
                
                if 'Payment Method Risk' in risk_factors:
                    payment_delay = customer['Payment Delay']
                    if payment_delay > 0:
                        analysis += f"**💳 Payment Issues**: Customer has {payment_delay} days payment delay.\n"
                        analysis += f"- **Payment Support**: Offer flexible payment plans or grace periods\n"
                        analysis += f"- **Auto-pay Setup**: Help set up automatic payments with discount\n"
                        analysis += f"- **Financial Assistance**: Consider payment plan options\n\n"
                
                if 'Support Ticket Volume' in risk_factors:
                    support_calls = customer['Support Calls']
                    if support_calls > 2:
                        analysis += f"**🆘 Support Concerns**: Customer has made {support_calls} support calls, indicating potential service issues.\n"
                        analysis += f"- **Proactive Support**: Assign dedicated customer success manager\n"
                        analysis += f"- **Issue Resolution**: Prioritize resolution of outstanding support tickets\n"
                        analysis += f"- **Service Review**: Conduct satisfaction survey and address concerns\n\n"
                
                if 'Tenure Risk' in risk_factors:
                    tenure = customer['Tenure']
                    if tenure < 6:
                        analysis += f"**🆕 New Customer Risk**: Customer has only {tenure} months tenure.\n"
                        analysis += f"- **Onboarding**: Provide comprehensive welcome program\n"
                        analysis += f"- **Success Metrics**: Set clear expectations and success milestones\n"
                        analysis += f"- **Regular Check-ins**: Weekly touchpoints for first 3 months\n\n"
                
                if 'Financial Impact' in risk_factors:
                    monthly_spend = customer['Total Spend'] / max(customer['Tenure'], 1)
                    if monthly_spend > 100:
                        analysis += f"**💰 High-Value Customer**: Monthly spend of ${monthly_spend:.2f} indicates premium customer.\n"
                        analysis += f"- **VIP Treatment**: Offer premium support and dedicated account manager\n"
                        analysis += f"- **Exclusive Benefits**: Provide early access to new features\n"
                        analysis += f"- **Custom Solutions**: Explore enterprise-level customization options\n\n"
                
                if 'Recent Inactivity' in risk_factors:
                    last_interaction = customer['Last Interaction']
                    if last_interaction > 30:
                        analysis += f"**⏰ Inactivity Alert**: No interaction for {last_interaction} days.\n"
                        analysis += f"- **Re-engagement Campaign**: Send personalized re-engagement emails\n"
                        analysis += f"- **Win-back Offer**: Provide special incentives to return\n"
                        analysis += f"- **Success Story**: Share relevant customer success stories\n\n"
                
                # Customer-specific action plan
                analysis += f"""
### Action Plan for Customer {customer_id}:

**Priority Level**: {'HIGH' if churn_probability > 70 else 'MEDIUM' if churn_probability > 40 else 'LOW'}

**Next 30 Days**:
"""
                
                if churn_probability > 70:
                    analysis += f"- **Day 1-3**: Immediate outreach by senior account manager\n"
                    analysis += f"- **Day 4-7**: Schedule emergency retention call with executive team\n"
                    analysis += f"- **Day 8-14**: Implement personalized retention package\n"
                    analysis += f"- **Day 15-30**: Weekly progress reviews and strategy adjustments\n"
                elif churn_probability > 40:
                    analysis += f"- **Week 1**: Proactive check-in and value demonstration\n"
                    analysis += f"- **Week 2**: Present retention incentives and contract options\n"
                    analysis += f"- **Week 3**: Follow up on implemented strategies\n"
                    analysis += f"- **Week 4**: Assess progress and adjust approach\n"
                else:
                    analysis += f"- **Week 1**: Regular engagement and upselling opportunities\n"
                    analysis += f"- **Week 2**: Introduce loyalty program and referral incentives\n"
                    analysis += f"- **Week 3**: Explore premium feature adoption\n"
                    analysis += f"- **Week 4**: Plan for contract renewal discussions\n"
                
                analysis += f"""
**Success Metrics to Track**:
- Usage frequency improvement: Target {max(5, customer['Usage Frequency'] + 2)} times/month
- Support ticket resolution: Reduce to {max(0, customer['Support Calls'] - 1)} calls
- Engagement score: Increase by 25% within 60 days
- Contract upgrade: Convert to longer-term contract within 90 days

**Risk Mitigation Timeline**:
- **Immediate (0-7 days)**: Address critical risk factors
- **Short-term (8-30 days)**: Implement retention strategies
- **Medium-term (31-90 days)**: Monitor and optimize approach
- **Long-term (91+ days)**: Establish sustainable engagement patterns
"""
                
                return jsonify({'response': analysis})
                
        except Exception as e:
            logger.error(f"Customer analysis error: {str(e)}")
            return jsonify({'response': f"Sorry, I couldn't analyze customer {customer_id}. Please try again."}), 500

    # General queries - use the same data as dashboard
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.row_factory = dict_factory
            
            # Get comprehensive statistics matching dashboard
            cursor.execute("SELECT COUNT(*) as total FROM customers")
            total_customers = cursor.fetchone()['total']
            
            cursor.execute("""
                SELECT 
                    AVG(Tenure) as avg_tenure, 
                    AVG([Usage Frequency]) as avg_usage, 
                    AVG([Support Calls]) as avg_support,
                    AVG([Total Spend]) as avg_spend,
                    AVG(Age) as avg_age,
                    COUNT(CASE WHEN Churn = 1 THEN 1 END) as churned_count,
                    ROUND(COUNT(CASE WHEN Churn = 1 THEN 1 END) * 100.0 / COUNT(*), 2) as churn_rate
                FROM customers
            """)
            stats = cursor.fetchone()
            
            # Get churn factors distribution
            cursor.execute("""
                SELECT 
                    [Contract Length],
                    COUNT(*) as count,
                    ROUND(COUNT(CASE WHEN Churn = 1 THEN 1 END) * 100.0 / COUNT(*), 2) as churn_rate
                FROM customers 
                GROUP BY [Contract Length]
                ORDER BY churn_rate DESC
            """)
            contract_stats = cursor.fetchall()
            
            cursor.execute("""
                SELECT 
                    [Subscription Type],
                    COUNT(*) as count,
                    ROUND(COUNT(CASE WHEN Churn = 1 THEN 1 END) * 100.0 / COUNT(*), 2) as churn_rate
                FROM customers 
                GROUP BY [Subscription Type]
                ORDER BY churn_rate DESC
            """)
            subscription_stats = cursor.fetchall()
            
            context = f"""
Database Overview:
- Total Customers: {total_customers:,}
- Average Tenure: {stats['avg_tenure']:.1f} months
- Average Usage Frequency: {stats['avg_usage']:.1f} times/month
- Average Support Calls: {stats['avg_support']:.1f}
- Average Total Spend: ${stats['avg_spend']:.2f}
- Average Age: {stats['avg_age']:.1f} years
- Overall Churn Rate: {stats['churn_rate']}%

Key Insights:
- {stats['churned_count']:,} customers have churned ({stats['churn_rate']}% of total)
- {total_customers - stats['churned_count']:,} customers are active ({100 - stats['churn_rate']}% retention rate)

Contract Length Analysis:
{chr(10).join([f"- {row['Contract Length']}: {row['churn_rate']}% churn rate ({row['count']} customers)" for row in contract_stats])}

Subscription Type Analysis:
{chr(10).join([f"- {row['Subscription Type']}: {row['churn_rate']}% churn rate ({row['count']} customers)" for row in subscription_stats])}

Critical Risk Factors Identified:
- Monthly contracts show highest churn rates
- Low usage frequency correlates with increased churn
- High support call volume indicates service dissatisfaction
- Payment delays are strong churn predictors
- New customers (0-6 months) are most vulnerable
- High-value customers need special attention

Recommended Actions:
- Focus retention efforts on monthly contract customers
- Implement usage improvement programs for low-engagement users
- Enhance support quality to reduce ticket volume
- Offer flexible payment options for delayed payments
- Provide intensive onboarding for new customers
- Develop VIP programs for high-value customers
"""

        prompt = f"""
You are an AI assistant for a customer churn dashboard. Use the following context from the customer database to answer user questions about churn, risk factors, and retention strategies. Be actionable and insightful.

Context: {context}

User Question: {user_message}

Provide a comprehensive, data-driven response with specific insights and actionable recommendations. Use bullet points for clarity.
"""
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or api_key == "your-openai-api-key-here":
            return jsonify({'response': "OpenAI API key not configured. Please set your OPENAI_API_KEY environment variable or add it to a .env file. See SETUP.md for instructions."}), 500
        
        client = openai.OpenAI(api_key=api_key)
        completion = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an expert in customer churn analytics. Provide actionable, data-driven insights and practical retention strategies. Use the provided data to give specific, accurate responses. Format responses with clear sections and bullet points."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0.7
        )
        ai_response = completion.choices[0].message.content
        return jsonify({'response': ai_response})
        
    except Exception as e:
        logger.error(f"General query error: {str(e)}")
        return jsonify({'response': f"Sorry, I couldn't process your request. Please try again."}), 500

@app.route('/api/customers/sample', methods=['GET'])
def get_sample_customers():
    """Get a few sample customer IDs for testing"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.row_factory = dict_factory
            cursor.execute("SELECT CustomerID FROM customers LIMIT 5")
            customers = cursor.fetchall()
            return jsonify({'customers': [str(c['CustomerID']) for c in customers]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Function to create a text representation of a customer for embedding
def customer_to_text(customer):
    # Calculate churn probability and factors
    churn_probability, risk_factors, strategies = predict_churn(customer)
    
    # Create comprehensive customer description
    text = f"""
Customer ID: {customer['CustomerID']}
Age: {customer['Age']} years
Gender: {customer['Gender']}
Tenure: {customer['Tenure']} months
Usage Frequency: {customer['Usage Frequency']} times/month
Support Calls: {customer['Support Calls']}
Payment Delay: {customer['Payment Delay']} days
Subscription Type: {customer['Subscription Type']}
Contract Length: {customer['Contract Length']}
Total Spend: ${customer['Total Spend']:.2f}
Last Interaction: {customer['Last Interaction']} days ago
Payment Method: {customer.get('PaymentMethod', 'Not specified')}

Churn Analysis:
- Churn Probability: {churn_probability}%
- Risk Factors: {', '.join([f"{factor} ({impact}%)" for factor, impact in risk_factors.items()])}
- Retention Focus: {strategies['retention_focus']}
- Engagement Strategy: {strategies['engagement_strategy']}
- Pricing Optimization: {strategies['pricing_optimization']}
- Service Enhancement: {strategies['service_enhancement']}
"""
    return text

# Initialize ChromaDB and embed only the first 10 customers at startup
def init_chromadb():
    global chroma_client, customer_collection
    try:
        # Initialize embeddings
        embeddings = OpenAIEmbeddings(openai_api_key=os.getenv("OPENAI_API_KEY"))
        
        # Initialize ChromaDB
        chroma_client = Chroma(
            collection_name="customers",
            embedding_function=embeddings,
            persist_directory="./chroma_db"
        )
        
        # Load only the first 10 customers from the database
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.row_factory = dict_factory
            cursor.execute("SELECT * FROM customers LIMIT 10")
            customers = cursor.fetchall()
            if customers:
                docs = [customer_to_text(c) for c in customers]
                ids = [str(c['CustomerID']) for c in customers]
                chroma_client.add_texts(texts=docs, ids=ids)
                logger.info(f"Added {len(customers)} customers to ChromaDB")
        
        customer_collection = chroma_client
        logger.info("ChromaDB initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing ChromaDB: {str(e)}")
        # Continue without ChromaDB if there's an error
        customer_collection = None

# Call ChromaDB initialization at startup
init_chromadb()

if __name__ == '__main__':
    app.run(debug=True, port=5000)


