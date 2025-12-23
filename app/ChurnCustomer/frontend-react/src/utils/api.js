const API_BASE_URL = 'http://localhost:8000';

class ChurnAPI {
  async request(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    console.log('Making API request:', url, config);
    try {
      const response = await fetch(url, config);
      console.log('API response status:', response.status);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data = await response.json();
      console.log('API response data:', data);
      return data;
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }

  async getAgents() {
    return this.request('/agents');
  }

  async getHighRiskCustomers(limit = 20) {
    return this.request(`/high-risk-customers?limit=${limit}`);
  }

  async predictChurn(data) {
    return this.request('/predict-churn', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getCustomerDetails(customerId) {
    return this.request(`/customer/${customerId}`);
  }

  async getApiInfo() {
    return this.request('/');
  }

  async getAgentLogs(customerId = null, region = null) {
    let url = '/agent-logs';
    const params = new URLSearchParams();
    if (customerId) params.append('customer_id', customerId);
    if (region) params.append('region', region);
    if (params.toString()) url += '?' + params.toString();
    return this.request(url);
  }
}

export default new ChurnAPI();