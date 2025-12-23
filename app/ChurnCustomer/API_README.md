# Enhanced Churn Prediction API

A comprehensive multi-agent system for customer churn prediction and analysis with advanced analytics and agent management capabilities.

## 🚀 Features

### 1. Agent Management
- **Endpoint**: `GET /agents`
- **Description**: Returns information about all available agents
- **Response Format**:
```json
{
  "agents": [
    {
      "agent_name": "ChurnPredictionAgent",
      "accuracy": 89.5,
      "status": "active"
    },
    {
      "agent_name": "NetworkAnalysisAgent", 
      "accuracy": 91.2,
      "status": "active"
    }
  ]
}
```

### 2. High-Risk Customer Identification
- **Endpoint**: `GET /high-risk-customers`
- **Parameters**: `limit` (optional, default: 20)
- **Description**: Returns customers with high churn probability (≥50%)
- **Response Format**:
```json
{
  "high_risk_customers": [
    {
      "customer_id": "CUST000123",
      "customer_name": "Customer_000123",
      "churn_probability": 85.2,
      "risk_level": "Critical",
      "satisfaction_score": 2,
      "tenure_months": 10,
      "monthly_charges": 2074.0,
      "recent_complaints": 1,
      "network_quality_score": 95.0
    }
  ]
}
```

### 3. Advanced Churn Prediction
- **Endpoint**: `POST /predict-churn`
- **Request Body**: `{"customer_id": "CUST000123"}`
- **Description**: Provides comprehensive churn analysis for a specific customer
- **Response Format**:
```json
{
  "agent_name": "ChurnPredictionAgent",
  "input": "Analyzing churn risk for customer CUST000123",
  "output": "Based on our analysis of Customer_000123, we've identified a high churn risk with a probability of 85.2%.\n\nKey factors contributing to this assessment:\n- Customer satisfaction score: 2/10\n- Tenure with us: 10 months\n- Recent complaints: 1\n- Network quality (call drop rate): 5.0%\n\nThe customer is currently on a postpaid plan worth $2074/month.\n\nOur recommendation is to proactively engage with this customer to address their concerns and offer targeted retention strategies.",
  "churn_probability": 85.2,
  "risk_level": "High",
  "customer_lifetime_value": 15678.50,
  "key_factors": [
    "Very low customer satisfaction",
    "Recent service complaints",
    "Poor network quality experience",
    "High-value customer (retention priority)"
  ]
}
```

### 4. Customer Details
- **Endpoint**: `GET /customer/{customer_id}`
- **Description**: Returns comprehensive customer information
- **Response**: Detailed customer profile including demographics, service details, and risk metrics

## 📊 Data Enhancement

The API automatically enhances customer data with:

- **Satisfaction Scores**: 1-10 scale based on service quality indicators
- **Network Quality Metrics**: Call drop rates and service performance
- **Churn Probability**: Calculated using multiple factors:
  - Customer satisfaction (40% weight)
  - Complaint history (20% weight)
  - Tenure (15% weight)
  - Network quality (15% weight)
  - NPS scores (10% weight)
- **Risk Levels**: Critical (≥70%), High (≥50%), Medium (≥30%), Low (<30%)
- **Customer Lifetime Value**: Revenue potential based on tenure and churn risk

## 🔧 Setup and Installation

### Prerequisites
```bash
pip install fastapi uvicorn pandas numpy langchain-openai pydantic
```

### Environment Variables
```bash
export AZURE_OPENAI_API_KEY="your_api_key_here"
export AZURE_OPENAI_ENDPOINT="your_endpoint_here"
export AZURE_OPENAI_CHAT_DEPLOYMENT_NAME="gpt-4o-mini"
export OPENAI_API_VERSION="2024-02-15-preview"
export OPENAI_API_TYPE="azure"
```

### Running the API
```bash
# Method 1: Direct run
python run_enhanced_api.py

# Method 2: Using uvicorn
uvicorn enhanced_churn_api:app --host 0.0.0.0 --port 8000 --reload
```

### Testing the API
```bash
python test_enhanced_api.py
```

## 📈 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API information and available endpoints |
| `/health` | GET | Health check and system status |
| `/agents` | GET | List all agents with accuracy and status |
| `/high-risk-customers` | GET | Get high-risk customers (churn ≥50%) |
| `/predict-churn` | POST | Detailed churn prediction for specific customer |
| `/customer/{customer_id}` | GET | Complete customer profile and metrics |
| `/docs` | GET | Interactive API documentation (Swagger UI) |

## 🎯 Use Cases

### 1. Customer Retention Dashboard
```python
import requests

# Get high-risk customers for retention team
response = requests.get("http://localhost:8000/high-risk-customers?limit=10")
high_risk = response.json()["high_risk_customers"]

for customer in high_risk:
    print(f"Alert: {customer['customer_id']} - {customer['churn_probability']}% churn risk")
```

### 2. Individual Customer Analysis
```python
# Analyze specific customer
customer_id = "CUST000123"
response = requests.post(
    "http://localhost:8000/predict-churn",
    json={"customer_id": customer_id}
)
analysis = response.json()
print(f"Churn Risk: {analysis['churn_probability']}%")
print(f"Key Issues: {', '.join(analysis['key_factors'])}")
```

### 3. Agent Performance Monitoring
```python
# Monitor agent performance
response = requests.get("http://localhost:8000/agents")
agents = response.json()["agents"]

for agent in agents:
    print(f"{agent['agent_name']}: {agent['accuracy']}% accuracy - {agent['status']}")
```

## 🔍 Key Improvements

1. **Enhanced Data Model**: Automatically calculates satisfaction scores, network quality metrics, and churn probabilities
2. **Multi-Factor Analysis**: Considers satisfaction, complaints, tenure, network quality, and NPS
3. **Risk Stratification**: Clear risk levels (Critical, High, Medium, Low) for prioritization
4. **Detailed Insights**: Comprehensive analysis with actionable recommendations
5. **Agent Management**: Track agent performance and status
6. **Customer Lifetime Value**: Financial impact assessment for retention decisions

## 📝 Response Examples

### Agents Endpoint Response
```json
{
  "agents": [
    {
      "agent_name": "ChurnPredictionAgent",
      "accuracy": 89.5,
      "status": "active"
    },
    {
      "agent_name": "NetworkAnalysisAgent",
      "accuracy": 91.2,
      "status": "active"
    },
    {
      "agent_name": "CustomerServiceAgent",
      "accuracy": 87.8,
      "status": "active"
    },
    {
      "agent_name": "RetentionAgent",
      "accuracy": 93.1,
      "status": "active"
    }
  ]
}
```

### High-Risk Customers Response
```json
{
  "high_risk_customers": [
    {
      "customer_id": "CUST000123",
      "customer_name": "Customer_000123",
      "churn_probability": 85.2,
      "risk_level": "Critical",
      "satisfaction_score": 2,
      "tenure_months": 10,
      "monthly_charges": 2074.0,
      "recent_complaints": 1,
      "network_quality_score": 95.0
    }
  ]
}
```

## 🚀 Getting Started

1. **Start the API**: `python run_enhanced_api.py`
2. **View Documentation**: Visit `http://localhost:8000/docs`
3. **Test Endpoints**: Run `python test_enhanced_api.py`
4. **Integrate**: Use the API endpoints in your applications

The API provides comprehensive churn prediction capabilities with detailed insights, agent management, and customer analytics to support data-driven retention strategies.