import { useState, useCallback } from 'react'
import ReactFlow, { MiniMap, Controls, Background, useNodesState, useEdgesState } from 'reactflow'
import 'reactflow/dist/style.css'
import ChurnAPI from './utils/api.js'

const initialNodes = [
  {
    id: '1',
    type: 'default',
    position: { x: 200, y: 25 },
    data: { label: 'Orchestrator Agent' },
    style: { background: '#3b82f6', color: 'white', border: '1px solid #1e40af' }
  },
  {
    id: '2',
    type: 'default',
    position: { x: 50, y: 125 },
    data: { label: 'Performance Agent' },
    style: { background: '#ef4444', color: 'white', border: '1px solid #dc2626' }
  },
  {
    id: '3',
    type: 'default',
    position: { x: 150, y: 125 },
    data: { label: 'Fault Analysis Agent' },
    style: { background: '#10b981', color: 'white', border: '1px solid #059669' }
  },
  {
    id: '4',
    type: 'default',
    position: { x: 250, y: 125 },
    data: { label: 'Service Management Agent' },
    style: { background: '#8b5cf6', color: 'white', border: '1px solid #7c3aed' }
  },
  {
    id: '5',
    type: 'default',
    position: { x: 350, y: 125 },
    data: { label: 'Customer Service Agent' },
    style: { background: '#f59e0b', color: 'white', border: '1px solid #d97706' }
  },
  {
    id: '6',
    type: 'default',
    position: { x: 200, y: 225 },
    data: { label: 'Notification Agent' },
    style: { background: '#06b6d4', color: 'white', border: '1px solid #0891b2' }
  }
]

const initialEdges = [
  { id: 'e1-2', source: '1', target: '2', animated: true },
  { id: 'e1-3', source: '1', target: '3', animated: true },
  { id: 'e1-4', source: '1', target: '4', animated: true },
  { id: 'e1-5', source: '1', target: '5', animated: true },
  { id: 'e2-6', source: '2', target: '6', animated: true },
  { id: 'e3-6', source: '3', target: '6', animated: true },
  { id: 'e4-6', source: '4', target: '6', animated: true },
  { id: 'e5-6', source: '5', target: '6', animated: true }
]

function App() {
  const [customerId, setCustomerId] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)
  const [agentLogs, setAgentLogs] = useState([])

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!customerId.trim()) return
    
    setLoading(true)
    try {
      const [prediction, customerDetails, logsData, agentsData] = await Promise.all([
        ChurnAPI.predictChurn({ customer_id: customerId }),
        ChurnAPI.getCustomerDetails(customerId),
        ChurnAPI.getAgentLogs(customerId),
        ChurnAPI.getAgents()
      ])
      
      setResults({
        customer: {
          name: customerDetails.customer_name,
          region: customerDetails.region,
          plan_type: customerDetails.plan_type,
          monthly_charges: customerDetails.monthly_charges
        },
        prediction,
        agents: agentsData.agents
      })
      setAgentLogs(logsData.logs)
    } catch (error) {
      console.error('Analysis failed:', error)
      alert(`Analysis failed: ${error.message}`)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="gradient-bg min-h-screen">
      <div className="max-w-7xl mx-auto px-6 py-8">
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-white mb-2">Customer Risk Analysis</h2>
          <p className="text-gray-300">Analyze customer churn risk and generate personalized retention strategies</p>
        </div>

        <div className="glass rounded-2xl p-6 mb-6">
          <h3 className="text-xl font-bold text-white mb-6">Customer Lookup & Analysis</h3>
          
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-300">Customer ID</label>
              <input 
                type="text" 
                value={customerId}
                onChange={(e) => setCustomerId(e.target.value)}
                placeholder="Enter customer ID (e.g., CUST000123)"
                className="w-full px-4 py-3 bg-gray-800/50 border border-gray-600/50 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button 
              type="submit"
              disabled={loading || !customerId.trim()}
              className="w-full px-8 py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-2xl text-lg font-semibold disabled:opacity-50"
            >
              {loading ? 'Analyzing...' : 'Analyze Customer'}
            </button>
          </form>
        </div>

        {results && (
          <div className="space-y-6">
            {/* Customer Profile */}
            <div className="glass rounded-3xl p-6">
              <h3 className="text-xl font-bold text-white mb-4">Customer Profile</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-gray-800/50 rounded-xl p-4">
                  <p className="text-gray-400 text-sm">Name</p>
                  <p className="text-white font-semibold">{results.customer.name}</p>
                </div>
                <div className="bg-gray-800/50 rounded-xl p-4">
                  <p className="text-gray-400 text-sm">Region</p>
                  <p className="text-white font-semibold">{results.customer.region}</p>
                </div>
                <div className="bg-gray-800/50 rounded-xl p-4">
                  <p className="text-gray-400 text-sm">Plan Type</p>
                  <p className="text-white font-semibold">{results.customer.plan_type}</p>
                </div>
                <div className="bg-gray-800/50 rounded-xl p-4">
                  <p className="text-gray-400 text-sm">Monthly Charges</p>
                  <p className="text-white font-semibold">${results.customer.monthly_charges}</p>
                </div>
              </div>
            </div>

            {/* Analysis Details */}
            <div className="grid grid-cols-4 gap-6">
              {/* Agent Fleet */}
              <div className="glass rounded-3xl p-6 col-span-1">
                <h3 className="text-xl font-bold text-white mb-4">Agent Fleet</h3>
                <div className="space-y-4">
                  {results.agents?.map((agent, index) => (
                    <div key={index} className="p-2 bg-blue-500/10 rounded-lg border border-blue-500/20">
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-blue-400 font-bold text-sm">{agent.agent_name}</span>
                        <span className="text-green-400 text-xs capitalize">{agent.status}</span>
                      </div>
                      <p className="text-gray-300 text-xs mb-2">{agent.description}</p>
                      <div className="grid grid-cols-3 gap-1 text-xs">
                        <div><span className="text-gray-500">Req:</span> <span className="text-white">{agent.requests}</span></div>
                        <div><span className="text-gray-500">Ok:</span> <span className="text-green-400">{agent.success}</span></div>
                        <div><span className="text-gray-500">Err:</span> <span className="text-red-400">{agent.errors}</span></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Agent Network */}
              <div className="glass rounded-3xl p-6 col-span-2">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-xl font-bold text-white">Agent Network</h3>
                  <span className="text-green-400 text-sm px-3 py-1 bg-green-500/20 rounded-full">Live</span>
                </div>
                <div className="h-80">
                  <ReactFlow
                    nodes={nodes}
                    edges={edges}
                    onNodesChange={onNodesChange}
                    onEdgesChange={onEdgesChange}
                    fitView
                  >
                    <Background variant="dots" gap={12} size={1} />
                  </ReactFlow>
                </div>
              </div>

              {/* Agent Input/Output */}
              <div className="glass rounded-3xl p-6 col-span-1">
                <h3 className="text-xl font-bold text-white mb-4">Agent Input/Output</h3>
                <div className="space-y-4">
                  <div className="relative group">
                    <div className="p-3 bg-blue-500/10 rounded-lg border-l-4 border-blue-500 cursor-pointer">
                      <div className="flex items-center mb-2">
                        <span className="text-blue-400 font-bold text-sm">📥 {results.prediction.agent_name}</span>
                      </div>
                      <p className="text-gray-300 text-xs mb-1">Input: {results.prediction.input.substring(0, 50)}...</p>
                      <div className="bg-gray-900/50 rounded p-2 mt-2 max-h-32 overflow-y-auto">
                        {agentLogs.map((log, index) => (
                          <div key={index} className="text-blue-400 text-xs font-mono">
                            [{log.timestamp}] {log.agent}: {log.message}
                          </div>
                        ))}
                      </div>
                    </div>
                    {/* Hover Popup */}
                    <div className="absolute left-full top-0 ml-2 w-80 bg-gray-800 border border-gray-600 rounded-lg p-4 opacity-0 group-hover:opacity-100 transition-opacity z-10 pointer-events-none">
                      <h4 className="text-white font-bold mb-2">{results.prediction.agent_name}</h4>
                      <div className="mb-2">
                        <p className="text-gray-400 text-xs">Input:</p>
                        <p className="text-gray-300 text-sm">{results.prediction.input}</p>
                      </div>
                      <div>
                        <p className="text-gray-400 text-xs">Output:</p>
                        <p className="text-green-400 text-sm">{results.prediction.output}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Analysis & Insights */}
            <div className="glass rounded-3xl p-6">
              <h3 className="text-xl font-bold text-white mb-4">Analysis & Insights</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-6">
                <div className="bg-gray-800/50 rounded-xl p-6 text-center">
                  <div className={`text-4xl font-bold mb-2 ${results.prediction.risk_level === 'Critical' ? 'text-red-400' : results.prediction.risk_level === 'High' ? 'text-orange-400' : results.prediction.risk_level === 'Medium' ? 'text-yellow-400' : 'text-green-400'}`}>
                    {results.prediction.churn_probability}%
                  </div>
                  <p className="text-gray-400">Churn Probability</p>
                </div>
                <div className="bg-gray-800/50 rounded-xl p-6 text-center">
                  <div className={`text-2xl font-bold mb-2 ${results.prediction.risk_level === 'Critical' ? 'text-red-400' : results.prediction.risk_level === 'High' ? 'text-orange-400' : results.prediction.risk_level === 'Medium' ? 'text-yellow-400' : 'text-green-400'}`}>
                    {results.prediction.risk_level}
                  </div>
                  <p className="text-gray-400">Risk Level</p>
                </div>
                <div className="bg-gray-800/50 rounded-xl p-6 text-center">
                  <div className="text-2xl font-bold mb-2 text-green-400">
                    ${results.prediction.customer_lifetime_value?.toLocaleString()}
                  </div>
                  <p className="text-gray-400">Customer Lifetime Value</p>
                </div>
              </div>
              <div className="mb-6">
                <h4 className="text-lg font-semibold text-white mb-3">Analysis Output</h4>
                <div className="bg-gray-900/50 rounded-lg p-4 max-h-48 overflow-y-auto">
                  <p className="text-gray-300 text-sm whitespace-pre-line">{results.prediction.output}</p>
                </div>
              </div>
              <div>
                <h4 className="text-lg font-semibold text-white mb-3">Key Risk Factors</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  {results.prediction.key_factors?.map((factor, index) => (
                    <div key={index} className="flex items-center bg-gray-800/30 rounded-lg p-3">
                      <div className="w-2 h-2 bg-orange-400 rounded-full mr-3"></div>
                      <span className="text-gray-300">{factor}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default App