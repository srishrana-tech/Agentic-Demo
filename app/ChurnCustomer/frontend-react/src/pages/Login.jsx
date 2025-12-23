import { useState } from 'react'
import { Brain, ArrowLeft } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

const Login = () => {
  const [isLogin, setIsLogin] = useState(true)
  const navigate = useNavigate()

  return (
    <div className="gradient-bg min-h-screen">
      <div className="min-h-screen flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-md">
          <div className="text-center mb-8">
            <div className="w-16 h-16 bg-gradient-to-r from-blue-500 to-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <Brain className="w-8 h-8 text-white" />
            </div>
            <h1 className="text-3xl font-bold text-white mb-2">Welcome to AURA</h1>
            <p className="text-gray-300">Customer Retention Intelligence Platform</p>
          </div>

          <div className="glass rounded-2xl p-1 mb-6">
            <div className="grid grid-cols-2 gap-1">
              <button 
                onClick={() => setIsLogin(true)}
                className={`py-2 px-4 rounded-xl font-medium transition-all duration-300 ${
                  isLogin ? 'bg-blue-600 text-white' : 'text-gray-300'
                }`}
              >
                Sign In
              </button>
              <button 
                onClick={() => setIsLogin(false)}
                className={`py-2 px-4 rounded-xl font-medium transition-all duration-300 ${
                  !isLogin ? 'bg-blue-600 text-white' : 'text-gray-300'
                }`}
              >
                Sign Up
              </button>
            </div>
          </div>

          <div className="glass rounded-2xl p-6">
            <form className="space-y-4">
              {!isLogin && (
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">Full Name</label>
                  <input 
                    type="text" 
                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-600/50 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="Enter your full name"
                  />
                </div>
              )}
              
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Email</label>
                <input 
                  type="email" 
                  className="w-full px-4 py-3 bg-gray-800/50 border border-gray-600/50 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="Enter your email"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">Password</label>
                <input 
                  type="password" 
                  className="w-full px-4 py-3 bg-gray-800/50 border border-gray-600/50 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder={isLogin ? "Enter your password" : "Create a password"}
                />
              </div>

              <button 
                type="button"
                onClick={() => navigate('/analysis')}
                className={`w-full py-3 text-white rounded-xl font-medium focus:outline-none focus:ring-2 transition-all duration-300 flex items-center justify-center ${
                  isLogin 
                    ? 'bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 focus:ring-blue-500' 
                    : 'bg-gradient-to-r from-green-600 to-blue-600 hover:from-green-700 hover:to-blue-700 focus:ring-green-500'
                }`}
              >
                <span>{isLogin ? 'Sign In' : 'Create Account'}</span>
              </button>
            </form>
          </div>

          <div className="text-center mt-6">
            <button 
              onClick={() => navigate('/')}
              className="text-gray-400 hover:text-white transition-colors text-sm"
            >
              <ArrowLeft className="w-4 h-4 inline mr-1" />
              Back to Welcome
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Login