import { Brain, LayoutDashboard, Settings, Info, LogOut } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { useNavigate } from 'react-router-dom'

const Header = ({ title = "AURA", subtitle = "Customer Intelligence Platform" }) => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  return (
    <div className="w-full glass border-b border-white/10">
      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="flex items-center justify-between">
          {/* Logo & Title */}
          <div className="flex items-center space-x-4">
            <div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-purple-600 rounded-2xl flex items-center justify-center">
              <Brain className="w-7 h-7 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">{title}</h1>
              <p className="text-sm text-gray-300">{subtitle}</p>
            </div>
          </div>

          {/* Navigation & User */}
          <div className="flex items-center space-x-6">
            <button 
              onClick={() => navigate('/analytics')}
              className="flex items-center px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-all duration-300"
            >
              <LayoutDashboard className="w-4 h-4 mr-2" />
              Command Center
            </button>
            
            <button 
              onClick={() => navigate('/config')}
              className="flex items-center px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-all duration-300"
            >
              <Settings className="w-4 h-4 mr-2" />
              AI Config
            </button>
            
            <button 
              onClick={() => navigate('/about')}
              className="flex items-center px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-all duration-300"
            >
              <Info className="w-4 h-4 mr-2" />
              About
            </button>
            
            {/* User Menu */}
            {user && (
              <div className="flex items-center space-x-3 px-4 py-2 bg-white/5 rounded-xl">
                <div className="w-8 h-8 bg-blue-500 rounded-full flex items-center justify-center">
                  <span className="text-sm font-bold">{user.name?.charAt(0) || 'U'}</span>
                </div>
                <div className="text-right">
                  <p className="text-sm font-medium text-white">{user.name || 'User'}</p>
                  <p className="text-xs text-gray-400">{user.email || ''}</p>
                </div>
                <button 
                  onClick={handleLogout}
                  className="p-1 hover:bg-white/10 rounded-lg transition-colors"
                >
                  <LogOut className="w-4 h-4 text-gray-400" />
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default Header