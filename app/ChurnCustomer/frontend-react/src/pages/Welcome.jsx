import { Brain, TrendingUp, Zap, Shield, Play, DollarSign, Target, LogIn, UserPlus, Info } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

const Welcome = () => {
  const navigate = useNavigate()

  return (
    <div className="gradient-bg min-h-screen">
      {/* Header with Auth Buttons */}
      <div className="w-full glass border-b border-white/10">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            {/* Logo */}
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
                <Brain className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-white">AURA</h1>
                <p className="text-sm text-gray-300">Retention Platform</p>
              </div>
            </div>

            {/* Auth Buttons */}
            <div className="flex items-center space-x-4">
              <button 
                onClick={() => navigate('/about')}
                className="px-4 py-2 text-white hover:bg-white/10 rounded-xl transition-all duration-300"
              >
                About
              </button>
              <button 
                onClick={() => navigate('/login')}
                className="px-4 py-2 text-white hover:bg-white/10 rounded-xl transition-all duration-300"
              >
                <LogIn className="w-4 h-4 mr-2 inline" />
                Sign In
              </button>
              <button 
                onClick={() => navigate('/login?mode=signup')}
                className="px-4 py-2 bg-gradient-to-r from-blue-500 to-purple-600 text-white rounded-xl hover:from-blue-600 hover:to-purple-700 transition-all duration-300"
              >
                <UserPlus className="w-4 h-4 mr-2 inline" />
                Sign Up
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="min-h-screen flex items-center justify-center px-6 pt-16">
        <div className="max-w-4xl mx-auto text-center">
          {/* Hero Section */}
          <div className="mb-12">
            <div className="w-32 h-32 mx-auto mb-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-3xl flex items-center justify-center hero-animation">
              <Brain className="w-16 h-16 text-white" />
            </div>
            
            <h1 className="text-6xl font-bold text-white mb-6">
              Welcome to <span className="bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">AURA</span>
            </h1>
            
            <p className="text-xl text-gray-300 mb-8 max-w-2xl mx-auto">
              Agentic Unified Retention Assistant - Your AI-powered customer retention platform that predicts, prevents, and resolves customer churn before it happens.
            </p>
            
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
              <div className="glass rounded-2xl p-6">
                <div className="w-12 h-12 bg-blue-500/20 rounded-xl flex items-center justify-center mx-auto mb-4">
                  <TrendingUp className="w-6 h-6 text-blue-400" />
                </div>
                <h3 className="text-lg font-bold text-white mb-2">Predictive Analytics</h3>
                <p className="text-gray-400 text-sm">Identify at-risk customers 90 days in advance with 85% accuracy</p>
              </div>
              
              <div className="glass rounded-2xl p-6">
                <div className="w-12 h-12 bg-purple-500/20 rounded-xl flex items-center justify-center mx-auto mb-4">
                  <Zap className="w-6 h-6 text-purple-400" />
                </div>
                <h3 className="text-lg font-bold text-white mb-2">AI Interventions</h3>
                <p className="text-gray-400 text-sm">Automated, personalized retention campaigns with 67.5% success rate</p>
              </div>
              
              <div className="glass rounded-2xl p-6">
                <div className="w-12 h-12 bg-green-500/20 rounded-xl flex items-center justify-center mx-auto mb-4">
                  <Shield className="w-6 h-6 text-green-400" />
                </div>
                <h3 className="text-lg font-bold text-white mb-2">Revenue Protection</h3>
                <p className="text-gray-400 text-sm">Protect $28M revenue at risk with 2.3x ROI on retention investment</p>
              </div>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="space-y-4">
            <div className="flex flex-col sm:flex-row gap-4 justify-center">
              <button 
                onClick={() => navigate('/login')}
                className="px-8 py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-2xl hover:from-blue-700 hover:to-purple-700 focus:outline-none focus:ring-2 focus:ring-blue-500 flex items-center justify-center text-lg font-semibold transition-all duration-300 transform hover:scale-105"
              >
                <Brain className="w-5 h-5 mr-3" />
                Get Started
              </button>
              
              <button 
                onClick={() => alert('AURA Features:\n\n✅ Predictive customer churn analysis\n✅ AI-powered retention campaigns\n✅ Real-time analytics dashboard\n✅ Personalized customer insights\n✅ Revenue protection strategies\n\nClick "Get Started" to access the platform!')}
                className="px-8 py-4 glass text-white rounded-2xl hover:bg-white/10 focus:outline-none focus:ring-2 focus:ring-gray-400 flex items-center justify-center text-lg font-semibold transition-all duration-300"
              >
                <Play className="w-5 h-5 mr-3" />
                View Features
              </button>
            </div>
          </div>

          {/* Features Grid */}
          <div className="mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="text-center">
              <div className="w-16 h-16 bg-red-500/20 rounded-xl flex items-center justify-center mx-auto mb-4">
                <Info className="w-8 h-8 text-red-400" />
              </div>
              <h4 className="text-white font-bold mb-2">1,500 Customers</h4>
              <p className="text-gray-400 text-sm">483 High Risk</p>
            </div>
            
            <div className="text-center">
              <div className="w-16 h-16 bg-green-500/20 rounded-xl flex items-center justify-center mx-auto mb-4">
                <DollarSign className="w-8 h-8 text-green-400" />
              </div>
              <h4 className="text-white font-bold mb-2">$1.2M Saved</h4>
              <p className="text-gray-400 text-sm">This Month</p>
            </div>
            
            <div className="text-center">
              <div className="w-16 h-16 bg-purple-500/20 rounded-xl flex items-center justify-center mx-auto mb-4">
                <Brain className="w-8 h-8 text-purple-400" />
              </div>
              <h4 className="text-white font-bold mb-2">67.5% Success</h4>
              <p className="text-gray-400 text-sm">AI Interventions</p>
            </div>
            
            <div className="text-center">
              <div className="w-16 h-16 bg-blue-500/20 rounded-xl flex items-center justify-center mx-auto mb-4">
                <Target className="w-8 h-8 text-blue-400" />
              </div>
              <h4 className="text-white font-bold mb-2">2.3x ROI</h4>
              <p className="text-gray-400 text-sm">Return on Investment</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Welcome