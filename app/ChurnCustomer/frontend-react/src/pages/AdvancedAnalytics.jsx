import { useState, useEffect } from 'react'
import { Brain, Users, Megaphone, BarChart3, Lightbulb, UserSearch, Settings, Info, LogOut, RefreshCw } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { useNavigate } from 'react-router-dom'
import Plot from 'react-plotly.js'

const AdvancedAnalytics = () => {
  const { user, logout, isAuthenticated } = useAuth()
  const navigate = useNavigate()
  const [activeView, setActiveView] = useState('overview')
  const [metrics] = useState({
    totalCustomers: 1500,
    revenueAtRisk: 2800000,
    revenueSaved: 1200000,
    aiInterventionRate: 67.5
  })

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login')
    }
  }, [isAuthenticated, navigate])

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const formatNumber = (num) => new Intl.NumberFormat('en-IN').format(num)
  const formatCurrency = (amount) => '$' + (amount / 1000000).toFixed(1) + 'M'

  const getViewTitle = () => {
    const titles = {
      'overview': 'Executive Overview',
      'customers': 'Customer Analysis',
      'campaigns': 'Campaign Management',
      'analytics': 'Advanced Analytics',
      'insights': 'AI Insights'
    }
    return titles[activeView] || 'Dashboard'
  }

  const getViewSubtitle = () => {
    const subtitles = {
      'overview': 'Key metrics and performance indicators',
      'customers': 'Customer segmentation and risk analysis',
      'campaigns': 'Active retention campaigns and performance',
      'analytics': 'Advanced analytics and reporting',
      'insights': 'AI-powered predictive insights and recommendations'
    }
    return subtitles[activeView] || ''
  }

  if (!isAuthenticated) {
    return null
  }

  return (
    <div className="bg-gray-900 text-white overflow-hidden h-screen flex">
      {/* Left Sidebar Navigation */}
      <div className="w-64 bg-gradient-to-b from-slate-800 to-slate-700 shadow-2xl">
        {/* Header */}
        <div className="p-6 border-b border-gray-600/50">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
              <Brain className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">AURA</h1>
              <p className="text-sm text-gray-300">Command Center</p>
            </div>
          </div>
        </div>

        {/* Navigation Menu */}
        <nav className="p-4 space-y-2">
          {[
            { id: 'overview', icon: BarChart3, label: 'Executive Overview' },
            { id: 'customers', icon: Users, label: 'Customer Analysis' },
            { id: 'campaigns', icon: Megaphone, label: 'Campaigns' },
            { id: 'analytics', icon: BarChart3, label: 'Advanced Analytics' },
            { id: 'insights', icon: Lightbulb, label: 'AI Insights' }
          ].map(({ id, icon: Icon, label }) => (
            <button
              key={id}
              onClick={() => setActiveView(id)}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-left transition-all duration-300 ${
                activeView === id 
                  ? 'bg-blue-600/30 border-r-3 border-blue-500' 
                  : 'hover:bg-blue-600/20 hover:translate-x-1'
              }`}
            >
              <Icon className="w-5 h-5" />
              <span>{label}</span>
            </button>
          ))}
          
          <hr className="border-gray-600/50 my-4" />
          
          <button 
            onClick={() => navigate('/analysis')}
            className="w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-left hover:bg-blue-600/20 hover:translate-x-1 transition-all duration-300"
          >
            <UserSearch className="w-5 h-5" />
            <span>Customer Lookup</span>
          </button>
          
          <button 
            onClick={() => navigate('/config')}
            className="w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-left hover:bg-blue-600/20 hover:translate-x-1 transition-all duration-300"
          >
            <Settings className="w-5 h-5" />
            <span>AI Configuration</span>
          </button>
          
          <button 
            onClick={() => navigate('/about')}
            className="w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-left hover:bg-blue-600/20 hover:translate-x-1 transition-all duration-300"
          >
            <Info className="w-5 h-5" />
            <span>About AURA</span>
          </button>
        </nav>

        {/* User Info */}
        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-gray-600/50">
          <div className="flex items-center space-x-3">
            <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
              <span className="text-sm font-bold">{user?.name?.charAt(0) || 'U'}</span>
            </div>
            <div className="flex-1">
              <p className="text-sm font-medium">{user?.name || 'User'}</p>
              <p className="text-xs text-gray-400">{user?.email || ''}</p>
            </div>
            <button onClick={handleLogout} className="p-1 hover:bg-gray-600/50 rounded">
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 gradient-bg overflow-hidden">
        {/* Top Header */}
        <div className="h-16 border-b border-gray-600/50 flex items-center justify-between px-6">
          <div>
            <h2 className="text-2xl font-bold text-white">{getViewTitle()}</h2>
            <p className="text-sm text-gray-400">{getViewSubtitle()}</p>
          </div>
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2 px-3 py-2 bg-green-500/20 rounded-lg">
              <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-sm text-green-400">Live Data</span>
            </div>
            <button className="p-2 hover:bg-gray-600/50 rounded-lg transition-colors">
              <RefreshCw className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Content Area */}
        <div className="h-full overflow-y-auto p-6">
          {/* Executive Overview */}
          {activeView === 'overview' && (
            <div className="space-y-6">
              {/* KPI Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <div className="glass rounded-2xl p-6 cursor-pointer hover:scale-105 transition-transform bg-gradient-to-br from-blue-500/10 to-purple-500/10 border border-blue-500/20">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-gray-300 text-sm">Total Customers</p>
                      <p className="text-3xl font-bold text-white">{formatNumber(metrics.totalCustomers)}</p>
                      <p className="text-green-400 text-sm mt-1">+12% YoY</p>
                    </div>
                    <div className="w-12 h-12 bg-blue-500/20 rounded-xl flex items-center justify-center">
                      <Users className="w-6 h-6 text-blue-400" />
                    </div>
                  </div>
                </div>

                <div className="glass rounded-2xl p-6 cursor-pointer hover:scale-105 transition-transform bg-gradient-to-br from-red-500/10 to-orange-500/10 border border-red-500/20">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-gray-300 text-sm">Revenue at Risk</p>
                      <p className="text-3xl font-bold text-red-400">{formatCurrency(metrics.revenueAtRisk)}</p>
                      <p className="text-red-400 text-sm mt-1">32.2% High Risk</p>
                    </div>
                    <div className="w-12 h-12 bg-red-500/20 rounded-xl flex items-center justify-center">
                      <BarChart3 className="w-6 h-6 text-red-400" />
                    </div>
                  </div>
                </div>

                <div className="glass rounded-2xl p-6 cursor-pointer hover:scale-105 transition-transform bg-gradient-to-br from-green-500/10 to-emerald-500/10 border border-green-500/20">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-gray-300 text-sm">Revenue Saved</p>
                      <p className="text-3xl font-bold text-green-400">{formatCurrency(metrics.revenueSaved)}</p>
                      <p className="text-green-400 text-sm mt-1">This Month</p>
                    </div>
                    <div className="w-12 h-12 bg-green-500/20 rounded-xl flex items-center justify-center">
                      <BarChart3 className="w-6 h-6 text-green-400" />
                    </div>
                  </div>
                </div>

                <div className="glass rounded-2xl p-6 cursor-pointer hover:scale-105 transition-transform bg-gradient-to-br from-purple-500/10 to-pink-500/10 border border-purple-500/20">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-gray-300 text-sm">AI Success Rate</p>
                      <p className="text-3xl font-bold text-purple-400">{metrics.aiInterventionRate}%</p>
                      <p className="text-purple-400 text-sm mt-1">2.3x ROI</p>
                    </div>
                    <div className="w-12 h-12 bg-purple-500/20 rounded-xl flex items-center justify-center">
                      <Brain className="w-6 h-6 text-purple-400" />
                    </div>
                  </div>
                </div>
              </div>

              {/* Charts Row */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div className="glass rounded-2xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4">Churn Risk Distribution</h3>
                  <Plot
                    data={[{
                      values: [483, 492, 525],
                      labels: ['High Risk', 'Medium Risk', 'Low Risk'],
                      type: 'pie',
                      marker: {
                        colors: ['#ef4444', '#f59e0b', '#10b981']
                      }
                    }]}
                    layout={{
                      paper_bgcolor: 'transparent',
                      plot_bgcolor: 'transparent',
                      font: { color: 'white' },
                      showlegend: true,
                      legend: { 
                        orientation: "h",
                        y: -0.1
                      },
                      height: 300
                    }}
                    config={{ responsive: true }}
                    style={{ width: '100%', height: '300px' }}
                  />
                </div>
                <div className="glass rounded-2xl p-6">
                  <h3 className="text-xl font-bold text-white mb-4">Regional Performance</h3>
                  <Plot
                    data={[{
                      x: ['Mumbai', 'Delhi', 'Bangalore', 'Chennai'],
                      y: [234, 198, 267, 189],
                      type: 'bar',
                      marker: {
                        color: ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6']
                      }
                    }]}
                    layout={{
                      paper_bgcolor: 'transparent',
                      plot_bgcolor: 'transparent',
                      font: { color: 'white' },
                      xaxis: { color: 'white' },
                      yaxis: { color: 'white' },
                      height: 300
                    }}
                    config={{ responsive: true }}
                    style={{ width: '100%', height: '300px' }}
                  />
                </div>
              </div>
            </div>
          )}

          {/* Customer Analysis View */}
          {activeView === 'customers' && (
            <div className="space-y-6">
              <div className="glass rounded-2xl p-6">
                <h3 className="text-xl font-bold text-white mb-6">Customer Segmentation Analysis</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <div className="p-4 bg-red-500/10 rounded-xl border border-red-500/20">
                    <h4 className="text-red-400 font-bold mb-2">High-Value At-Risk</h4>
                    <p className="text-3xl font-bold text-white mb-2">89</p>
                    <p className="text-gray-300 text-sm">$800+ monthly, 60%+ churn risk</p>
                    <p className="text-red-400 font-bold mt-2">$890K Revenue Risk</p>
                  </div>
                  <div className="p-4 bg-blue-500/10 rounded-xl border border-blue-500/20">
                    <h4 className="text-blue-400 font-bold mb-2">New Customer Flight Risk</h4>
                    <p className="text-3xl font-bold text-white mb-2">156</p>
                    <p className="text-gray-300 text-sm">≤6 months tenure, 50%+ churn risk</p>
                    <p className="text-blue-400 font-bold mt-2">Early Intervention Needed</p>
                  </div>
                  <div className="p-4 bg-yellow-500/10 rounded-xl border border-yellow-500/20">
                    <h4 className="text-yellow-400 font-bold mb-2">Satisfaction Recovery</h4>
                    <p className="text-3xl font-bold text-white mb-2">203</p>
                    <p className="text-gray-300 text-sm">≤4 satisfaction score, 40%+ churn risk</p>
                    <p className="text-yellow-400 font-bold mt-2">Service Recovery Program</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Other views can be added similarly */}
          {activeView === 'campaigns' && (
            <div className="glass rounded-2xl p-6">
              <h3 className="text-xl font-bold text-white mb-6">Active Retention Campaigns</h3>
              <div className="p-4 bg-gradient-to-r from-green-500/10 to-blue-500/10 rounded-xl border border-green-500/20">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="text-green-400 font-bold">High-Value Retention Drive</h4>
                  <span className="text-green-400 text-sm px-3 py-1 bg-green-500/20 rounded-full">🎯 ACTIVE</span>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-gray-300">Offers Sent</p>
                    <p className="text-white font-bold text-lg">450</p>
                  </div>
                  <div>
                    <p className="text-gray-300">Acceptance Rate</p>
                    <p className="text-green-400 font-bold text-lg">64.4%</p>
                  </div>
                  <div>
                    <p className="text-gray-300">Revenue Saved</p>
                    <p className="text-white font-bold text-lg">$875K</p>
                  </div>
                  <div>
                    <p className="text-gray-300">Customers Retained</p>
                    <p className="text-white font-bold text-lg">290</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeView === 'insights' && (
            <div className="glass rounded-2xl p-6">
              <h3 className="text-xl font-bold text-white mb-6">AI-Powered Predictive Insights</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                <div className="p-4 bg-red-500/10 rounded-xl border border-red-500/20">
                  <div className="flex items-center mb-3">
                    <BarChart3 className="w-5 h-5 text-red-400 mr-2" />
                    <h4 className="text-red-400 font-bold">Critical Satisfaction Alert</h4>
                  </div>
                  <p className="text-white text-sm mb-3">127 high-risk customers have very low satisfaction scores (≤3/10)</p>
                  <div className="text-red-400 font-bold text-sm">🚨 Immediate customer service intervention required</div>
                </div>
                <div className="p-4 bg-yellow-500/10 rounded-xl border border-yellow-500/20">
                  <div className="flex items-center mb-3">
                    <BarChart3 className="w-5 h-5 text-yellow-400 mr-2" />
                    <h4 className="text-yellow-400 font-bold">Network Quality Impact</h4>
                  </div>
                  <p className="text-white text-sm mb-3">89 high-risk customers experiencing network quality issues</p>
                  <div className="text-yellow-400 font-bold text-sm">🔧 Network optimization needed</div>
                </div>
                <div className="p-4 bg-blue-500/10 rounded-xl border border-blue-500/20">
                  <div className="flex items-center mb-3">
                    <BarChart3 className="w-5 h-5 text-blue-400 mr-2" />
                    <h4 className="text-blue-400 font-bold">High-Value Opportunity</h4>
                  </div>
                  <p className="text-white text-sm mb-3">156 high-value customers at medium risk</p>
                  <div className="text-blue-400 font-bold text-sm">🎯 Proactive retention opportunity</div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default AdvancedAnalytics