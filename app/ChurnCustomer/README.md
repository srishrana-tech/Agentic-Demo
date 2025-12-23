# Enhanced Churn Prediction API

A comprehensive multi-agent system for customer churn prediction and analysis.

## 🚀 Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements_enhanced.txt
   ```

2. **Start the API**:
   ```bash
   python run_enhanced_api.py
   ```

3. **Test the API**:
   ```bash
   python simple_test.py
   ```

4. **Interactive docs**: Visit `http://localhost:8000/docs`

## 📋 API Endpoints

- `GET /` - API info with sample data for testing
- `GET /agents` - Agent information with descriptions
- `GET /high-risk-customers` - High-risk customers (≥50% churn probability)
- `POST /predict-churn` - Churn prediction (customer_id OR region optional)
- `GET /customer/{customer_id}` - Customer details
- `GET /health` - Health check

## 🎯 Key Features

- **Flexible prediction**: Works with customer ID, region, or finds highest risk
- **Agent management**: Track agent performance and descriptions
- **Risk stratification**: Critical/High/Medium/Low risk levels
- **Sample data**: Built-in test data for easy API testing
- **Comprehensive analysis**: Detailed insights with actionable recommendations

## 📁 Project Structure

```
ChurnCustomer/
├── data/                          # CSV data files
├── enhanced_churn_api.py         # Main API implementation
├── run_enhanced_api.py           # API startup script
├── simple_test.py               # Quick API test
├── requirements_enhanced.txt    # Dependencies
├── API_README.md               # Detailed documentation
└── README.md                   # This file
```