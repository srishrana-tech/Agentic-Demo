import { useState, useEffect } from 'react'
import { UserSearch, Zap, User, AlertTriangle, TrendingUp, Users } from 'lucide-react'
import ChurnAPI from '../utils/api.js'

const CustomerAnalysis = () => {
  const [customerId, setCustomerId] = useState('')
  const [region, setRegion] = useState('')
  const [loading, setLoading] = useState(false)
  const [highRiskLoading, setHighRiskLoading] = useState(false)
  const [prediction, setPrediction] = useState(null)
  const [highRiskCustomers, setHighRiskCustomers] = useState([])
  const [agents, setAgents] = useState([])
  const [sampleData, setSampleData] = useState(null)
  const [customerDetails, setCustomerDetails] = useState(null)
  const [agentLogs, setAgentLogs] = useState([])

  useEffect(() => {
    loadInitialData()
  }, [])

  const loadInitialData = async () => {
    try {
      const [agentsData, apiInfo, logsData] = await Promise.all([
        ChurnAPI.getAgents(),
        ChurnAPI.getApiInfo(),
        ChurnAPI.getAgentLogs()
      ])
      
      setAgents(agentsData.agents)
      setSampleData(apiInfo.sample_data)
      setAgentLogs(logsData.logs)
    } catch (error) {
      console.error('Failed to load initial data:', error)
    }
  }

  const loadHighRiskCustomers = async () => {
    setHighRiskLoading(true)
    try {
      const highRiskData = await ChurnAPI.getHighRiskCustomers(10)
      setHighRiskCustomers(highRiskData.high_risk_customers)
    } catch (error) {
      console.error('Failed to load high-risk customers:', error)
    } finally {
      setHighRiskLoading(false)
    }
  }

  const analyzeCustomer = async (e) => {
    e.preventDefault()
    setLoading(true)
    console.log('Starting analysis...', { customerId, region })
    try {
      const data = {}
      if (customerId) data.customer_id = customerId
      if (region) data.region = region
      
      console.log('Calling API with data:', data)
      const [result, details] = await Promise.all([
        ChurnAPI.predictChurn(data),
        customerId ? ChurnAPI.getCustomerDetails(customerId) : Promise.resolve(null)
      ])
      
      console.log('API response:', { result, details })
      setPrediction(result)
      setCustomerDetails(details)
    } catch (error) {
      console.error('Prediction failed:', error)
      alert(`Prediction failed: ${error.message}`)
    } finally {
      setLoading(false)
    }
  }

  const getRiskColor = (level) => {
    switch (level) {
      case 'Critical': return 'text-red-400'
      case 'High': return 'text-orange-400'
      case 'Medium': return 'text-yellow-400'
      case 'Low': return 'text-green-400'
      default: return 'text-gray-400'
    }
  }

  return (
    <div className="gradient-bg min-h-screen">
      <div className="w-full glass border-b border-white/10">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-purple-600 rounded-2xl flex items-center justify-center">
                <span className="text-white font-bold">A</span>
              </div>
              <div>
                <h1 className="text-2xl font-bold text-white">AURA</h1>
                <p className="text-sm text-gray-300">Customer Intelligence Platform</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8">
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-white mb-2">Customer Risk Analysis</h2>
          <p className="text-gray-300">Analyze customer churn risk and generate personalized retention strategies</p>
        </div>

        {/* Agent Fleet */}
        <div className="glass rounded-2xl p-6 mb-6">
          <div className="flex items-center mb-4">
            <div className="w-10 h-10 bg-green-500/20 rounded-xl flex items-center justify-center mr-4">
              <Users className="w-6 h-6 text-green-400" />
            </div>
            <h3 className="text-xl font-bold text-white">Agent Fleet</h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
            {agents.map((agent, index) => (
              <div key={index} className="bg-gray-800/50 rounded-xl p-4">
                <div className="flex justify-between items-start mb-2">
                  <h4 className="text-white font-semibold">{agent.agent_name}</h4>
                  <span className="text-green-400 text-sm capitalize">{agent.status}</span>
                </div>
                <p className="text-gray-400 text-sm mb-3">{agent.description}</p>
                <div className="grid grid-cols-3 gap-2 text-xs">
                  <div className="text-center">
                    <div className="text-blue-400 font-bold">{agent.requests}</div>
                    <div className="text-gray-500">Requests</div>
                  </div>
                  <div className="text-center">
                    <div className="text-green-400 font-bold">{agent.success}</div>
                    <div className="text-gray-500">Success</div>
                  </div>
                  <div className="text-center">
                    <div className="text-red-400 font-bold">{agent.errors}</div>
                    <div className="text-gray-500">Errors</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
          
          {/* Agent Logs */}
          <div className="bg-gray-800/30 rounded-xl p-4">
            <h4 className="text-white font-semibold mb-3">Agent Logs</h4>
            <div className="space-y-2 max-h-32 overflow-y-auto">
              {agentLogs.map((log, index) => (
                <div key={index} className="text-sm text-gray-300 font-mono">
                  <span className="text-gray-500">[{log.timestamp}]</span> 
                  <span className="text-blue-400 ml-2">{log.agent}:</span> 
                  <span className="ml-2">{log.message}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="glass rounded-2xl p-6 mb-6">
          <div className="flex items-center mb-6">
            <div className="w-10 h-10 bg-blue-500/20 rounded-xl flex items-center justify-center mr-4">
              <UserSearch className="w-6 h-6 text-blue-400" />
            </div>
            <h3 className="text-xl font-bold text-white">Customer Lookup & Analysis</h3>
          </div>

          <form onSubmit={analyzeCustomer} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="block text-sm font-medium text-gray-300">Customer ID</label>
                <input 
                  type="text" 
                  value={customerId}
                  onChange={(e) => setCustomerId(e.target.value)}
                  placeholder={sampleData?.customer_ids?.[0] || "e.g., CUST000123"}
                  className="w-full px-4 py-3 bg-gray-800/50 border border-gray-600/50 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div className="space-y-2">
                <label className="block text-sm font-medium text-gray-300">Region</label>
                <select 
                  value={region}
                  onChange={(e) => setRegion(e.target.value)}
                  className="w-full px-4 py-3 bg-gray-800/50 border border-gray-600/50 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Select Region</option>
                  {sampleData?.regions?.map(r => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>
            </div>
            
            <div className="flex gap-4">
              <button 
                type="submit"
                disabled={loading}
                className="flex-1 px-8 py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-2xl hover:from-blue-700 hover:to-purple-700 disabled:opacity-50 flex items-center justify-center text-lg font-semibold"
              >
                {loading && <div className="loading-spinner mr-3"></div>}
                {!loading && <Zap className="w-5 h-5 mr-3" />}
                <span>{loading ? 'Analyzing Customer...' : 'Predict Churn Risk'}</span>
              </button>
              
              <button 
                type="button"
                onClick={loadHighRiskCustomers}
                disabled={highRiskLoading}
                className="px-8 py-4 bg-gradient-to-r from-red-600 to-orange-600 text-white rounded-2xl hover:from-red-700 hover:to-orange-700 disabled:opacity-50 flex items-center justify-center text-lg font-semibold"
              >
                {highRiskLoading && <div className="loading-spinner mr-3"></div>}
                {!highRiskLoading && <AlertTriangle className="w-5 h-5 mr-3" />}
                <span>{highRiskLoading ? 'Loading...' : 'Load High Risk'}</span>
              </button>
            </div>
            
            {sampleData && (
              <div className="text-sm text-gray-400">
                Sample IDs: {sampleData.customer_ids?.slice(0, 3).join(', ')}
              </div>
            )}
          </form>
        </div>

        {/* Input/Output Section */}
        {prediction && (
          <div className="glass rounded-3xl p-6 mb-6">
            <h3 className="text-xl font-bold text-white mb-6 flex items-center">
              <AlertTriangle className="w-5 h-5 mr-2 text-orange-400" />
              Agent Analysis Results
            </h3>
            
            {/* Agent Input/Output */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
              <div className="bg-gray-800/30 rounded-xl p-4">
                <h4 className="text-lg font-semibold text-white mb-3 flex items-center">
                  <div className="w-3 h-3 bg-blue-400 rounded-full mr-2"></div>
                  Agent Input
                </h4>
                <div className="bg-gray-900/50 rounded-lg p-3">
                  <p className="text-gray-300 text-sm font-mono">{prediction.input}</p>
                </div>
                <div className="mt-2 text-xs text-gray-400">
                  Agent: {prediction.agent_name}
                </div>
              </div>
              
              <div className="bg-gray-800/30 rounded-xl p-4">
                <h4 className="text-lg font-semibold text-white mb-3 flex items-center">
                  <div className="w-3 h-3 bg-green-400 rounded-full mr-2"></div>
                  Agent Output
                </h4>
                <div className="bg-gray-900/50 rounded-lg p-3 max-h-32 overflow-y-auto">
                  <p className="text-gray-300 text-sm whitespace-pre-line">{prediction.output}</p>
                </div>
              </div>
            </div>
            
            {/* Customer Details */}
            {customerDetails && (
              <div className="mb-6">
                <h4 className="text-lg font-semibold text-white mb-3">Customer Profile</h4>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="bg-gray-800/50 rounded-lg p-3">
                    <p className="text-gray-400 text-xs">Name</p>
                    <p className="text-white font-semibold">{customerDetails.customer_name}</p>
                  </div>
                  <div className="bg-gray-800/50 rounded-lg p-3">
                    <p className="text-gray-400 text-xs">Region</p>
                    <p className="text-white font-semibold">{customerDetails.region}</p>
                  </div>
                  <div className="bg-gray-800/50 rounded-lg p-3">
                    <p className="text-gray-400 text-xs">Plan</p>
                    <p className="text-white font-semibold">{customerDetails.plan_type}</p>
                  </div>
                  <div className="bg-gray-800/50 rounded-lg p-3">
                    <p className="text-gray-400 text-xs">Tenure</p>
                    <p className="text-white font-semibold">{customerDetails.tenure_months}m</p>
                  </div>
                </div>
              </div>
            )}
            
            {/* Risk Metrics */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
              <div className="bg-gray-800/50 rounded-xl p-6 text-center">
                <div className={`text-4xl font-bold mb-2 ${getRiskColor(prediction.risk_level)}`}>
                  {prediction.churn_probability}%
                </div>
                <p className="text-gray-400">Churn Probability</p>
              </div>
              <div className="bg-gray-800/50 rounded-xl p-6 text-center">
                <div className={`text-2xl font-bold mb-2 ${getRiskColor(prediction.risk_level)}`}>
                  {prediction.risk_level}
                </div>
                <p className="text-gray-400">Risk Level</p>
              </div>
              <div className="bg-gray-800/50 rounded-xl p-6 text-center">
                <div className="text-2xl font-bold mb-2 text-green-400">
                  ${prediction.customer_lifetime_value?.toLocaleString()}
                </div>
                <p className="text-gray-400">Customer Lifetime Value</p>
              </div>
            </div>
            
            {/* Key Factors */}
            <div>
              <h4 className="text-lg font-semibold text-white mb-3">Key Risk Factors</h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {prediction.key_factors?.map((factor, index) => (
                  <div key={index} className="flex items-center bg-gray-800/30 rounded-lg p-3">
                    <div className="w-2 h-2 bg-orange-400 rounded-full mr-3"></div>
                    <span className="text-gray-300">{factor}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* High Risk Customers */}
        {highRiskCustomers.length > 0 && (
          <div className="glass rounded-3xl p-6">
            <h3 className="text-xl font-bold text-white mb-6 flex items-center">
              <TrendingUp className="w-5 h-5 mr-2 text-red-400" />
              High-Risk Customers (≥50% Churn Risk)
            </h3>
            
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-600">
                    <th className="text-left py-3 px-4 text-gray-300 font-medium">Customer ID</th>
                    <th className="text-left py-3 px-4 text-gray-300 font-medium">Risk %</th>
                    <th className="text-left py-3 px-4 text-gray-300 font-medium">Level</th>
                    <th className="text-left py-3 px-4 text-gray-300 font-medium">Satisfaction</th>
                    <th className="text-left py-3 px-4 text-gray-300 font-medium">Monthly Charges</th>
                    <th className="text-left py-3 px-4 text-gray-300 font-medium">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {highRiskCustomers.map((customer, index) => (
                    <tr key={index} className="border-b border-gray-700/50 hover:bg-gray-800/30">
                      <td className="py-3 px-4 text-white font-mono">{customer.customer_id}</td>
                      <td className={`py-3 px-4 font-bold ${getRiskColor(customer.risk_level)}`}>
                        {customer.churn_probability}%
                      </td>
                      <td className={`py-3 px-4 font-semibold ${getRiskColor(customer.risk_level)}`}>
                        {customer.risk_level}
                      </td>
                      <td className="py-3 px-4 text-gray-300">{customer.satisfaction_score}/10</td>
                      <td className="py-3 px-4 text-gray-300">${customer.monthly_charges}</td>
                      <td className="py-3 px-4">
                        <button
                          onClick={() => {
                            setCustomerId(customer.customer_id)
                            setRegion('')
                          }}
                          className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium"
                        >
                          Analyze
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default CustomerAnalysis