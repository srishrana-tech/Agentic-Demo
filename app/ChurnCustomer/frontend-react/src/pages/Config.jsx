import { useState, useEffect } from 'react'
import { ArrowLeft, Home, ShieldAlert, CheckCircle, Key, Globe, Code, Cpu, Layers, Zap, Save, Trash2 } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { useNotification } from '../hooks/useNotification'
import { useNavigate } from 'react-router-dom'
import Header from '../components/Header'
import Notification from '../components/Notification'
import axios from 'axios'

const Config = () => {
  const { isAuthenticated } = useAuth()
  const { notifications, showNotification, removeNotification } = useNotification()
  const navigate = useNavigate()
  const [isLoading, setIsLoading] = useState(false)
  const [currentConfig, setCurrentConfig] = useState(null)
  const [config, setConfig] = useState({
    api_key: '',
    endpoint: '',
    api_version: '2024-02-15-preview',
    deployment_name: 'gpt-4o',
    embedding_deployment_name: 'text-embedding-ada-002'
  })

  useEffect(() => {
    if (!isAuthenticated) {
      navigate('/login')
      return
    }
    loadCurrentConfig()
  }, [isAuthenticated, navigate])

  const loadCurrentConfig = async () => {
    try {
      const response = await axios.get('/api/config/azure-openai')
      if (response.data.configured) {
        setCurrentConfig(response.data.config)
        setConfig({
          ...config,
          endpoint: response.data.config.endpoint,
          api_version: response.data.config.api_version,
          deployment_name: response.data.config.deployment_name,
          embedding_deployment_name: response.data.config.embedding_deployment_name || 'text-embedding-ada-002'
        })
      }
    } catch (error) {
      console.error('Error loading config:', error)
    }
  }

  const saveConfig = async (e) => {
    e.preventDefault()
    if (!validateForm()) return

    setIsLoading(true)
    try {
      const configData = { ...config }
      if (currentConfig && !configData.api_key) {
        delete configData.api_key
      }

      const response = await axios.post('/api/config/azure-openai', configData)
      showNotification('success', 'Configuration saved successfully!')
      await loadCurrentConfig()
      setConfig({ ...config, api_key: '' })
    } catch (error) {
      showNotification('error', error.response?.data?.detail || 'Failed to save configuration')
    } finally {
      setIsLoading(false)
    }
  }

  const testConnection = async () => {
    if (!config.endpoint) {
      showNotification('error', 'Please enter an endpoint URL')
      return
    }

    setIsLoading(true)
    try {
      const testConfig = { ...config }
      if (currentConfig && !testConfig.api_key) {
        testConfig.api_key = 'current'
      }

      const response = await axios.post('/api/config/azure-openai/test', testConfig)
      if (response.data.success) {
        showNotification('success', 'Connection test successful!')
      } else {
        showNotification('error', response.data.message || 'Connection test failed')
      }
    } catch (error) {
      showNotification('error', `Connection test error: ${error.response?.data?.message || error.message}`)
    } finally {
      setIsLoading(false)
    }
  }

  const clearConfig = async () => {
    if (!window.confirm('Clear Azure OpenAI configuration? This will remove all stored credentials.')) {
      return
    }

    setIsLoading(true)
    try {
      await axios.delete('/api/config/azure-openai')
      showNotification('success', 'Configuration cleared!')
      setCurrentConfig(null)
      setConfig({
        api_key: '',
        endpoint: '',
        api_version: '2024-02-15-preview',
        deployment_name: 'gpt-4o',
        embedding_deployment_name: 'text-embedding-ada-002'
      })
    } catch (error) {
      showNotification('error', 'Failed to clear configuration')
    } finally {
      setIsLoading(false)
    }
  }

  const validateForm = () => {
    if (!config.endpoint) {
      showNotification('error', 'Please enter the Azure OpenAI endpoint')
      return false
    }
    if (!config.api_version) {
      showNotification('error', 'Please enter the API version')
      return false
    }
    if (!config.deployment_name) {
      showNotification('error', 'Please enter the deployment name')
      return false
    }
    if (!currentConfig && !config.api_key) {
      showNotification('error', 'Please enter the API key')
      return false
    }
    return true
  }

  const maskValue = (value) => {
    if (!value) return ''
    return value.length > 30 ? value.substring(0, 30) + '...' : value
  }

  const maskApiKey = (key) => {
    if (!key) return ''
    return key.substring(0, 8) + '*'.repeat(Math.max(0, key.length - 12)) + key.substring(Math.max(8, key.length - 4))
  }

  if (!isAuthenticated) {
    return null
  }

  return (
    <div className="gradient-bg min-h-screen">
      {/* Navigation Header */}
      <div className="w-full glass border-b border-white/10">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <button onClick={() => navigate(-1)} className="p-2 hover:bg-white/10 rounded-xl transition-colors">
                <ArrowLeft className="w-5 h-5 text-white" />
              </button>
              <div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-purple-600 rounded-2xl flex items-center justify-center">
                <Cpu className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-white">AI Configuration</h1>
                <p className="text-sm text-gray-300">Azure OpenAI Settings</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <button 
                onClick={() => navigate('/analysis')}
                className="flex items-center px-4 py-2 rounded-xl bg-white/10 hover:bg-white/20 text-white transition-all duration-300"
              >
                <Home className="w-4 h-4 mr-2" />
                Dashboard
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-6 py-8">
        {/* Security Notice */}
        <div className="glass rounded-3xl p-6 mb-6 border-l-4 border-yellow-400">
          <div className="flex items-start space-x-3">
            <ShieldAlert className="w-6 h-6 text-yellow-400 mt-1" />
            <div>
              <h3 className="text-lg font-semibold text-white mb-2">Security Notice</h3>
              <p className="text-gray-300">Your credentials are stored temporarily in memory only and will be cleared when you log out or close the session.</p>
            </div>
          </div>
        </div>

        {/* Current Configuration Display */}
        {currentConfig && (
          <div className="glass rounded-3xl p-6 mb-6 card-hover">
            <div className="flex items-center mb-4">
              <CheckCircle className="w-6 h-6 text-green-400 mr-3" />
              <h3 className="text-xl font-bold text-white">Current Configuration</h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="flex justify-between">
                <span className="text-gray-300">Endpoint:</span>
                <span className="text-white font-mono text-sm">{maskValue(currentConfig.endpoint)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-300">API Version:</span>
                <span className="text-white font-mono text-sm">{currentConfig.api_version}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-300">Model:</span>
                <span className="text-white font-mono text-sm">{currentConfig.deployment_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-300">API Key:</span>
                <span className="text-gray-400 font-mono text-sm">{maskApiKey(currentConfig.api_key)}</span>
              </div>
            </div>
          </div>
        )}

        {/* Configuration Form */}
        <div className="glass rounded-3xl p-8 card-hover">
          <div className="flex items-center mb-6">
            <Cpu className="w-6 h-6 text-blue-400 mr-3" />
            <h2 className="text-2xl font-bold text-white">Azure OpenAI Configuration</h2>
          </div>

          <form onSubmit={saveConfig} className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* API Key */}
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  <Key className="w-4 h-4 inline mr-2" />
                  Azure OpenAI API Key *
                </label>
                <input 
                  type="password" 
                  value={config.api_key}
                  onChange={(e) => setConfig({...config, api_key: e.target.value})}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder={currentConfig ? 'Leave empty to keep current key' : 'Enter your Azure OpenAI API key'}
                  autoComplete="off"
                />
                <p className="text-xs text-gray-400 mt-1">Your API key from the Azure OpenAI resource</p>
              </div>

              {/* Endpoint */}
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  <Globe className="w-4 h-4 inline mr-2" />
                  Endpoint *
                </label>
                <input 
                  type="url" 
                  value={config.endpoint}
                  onChange={(e) => setConfig({...config, endpoint: e.target.value})}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="https://your-resource.openai.azure.com/"
                  required
                />
                <p className="text-xs text-gray-400 mt-1">Azure OpenAI resource endpoint</p>
              </div>

              {/* API Version */}
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  <Code className="w-4 h-4 inline mr-2" />
                  API Version *
                </label>
                <input 
                  type="text" 
                  value={config.api_version}
                  onChange={(e) => setConfig({...config, api_version: e.target.value})}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="2024-02-15-preview"
                  required
                />
                <p className="text-xs text-gray-400 mt-1">Azure OpenAI API version</p>
              </div>

              {/* Model Deployment */}
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  <Cpu className="w-4 h-4 inline mr-2" />
                  Model Deployment *
                </label>
                <input 
                  type="text" 
                  value={config.deployment_name}
                  onChange={(e) => setConfig({...config, deployment_name: e.target.value})}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="gpt-4o"
                  required
                />
                <p className="text-xs text-gray-400 mt-1">Your deployed model name</p>
              </div>

              {/* Embedding Deployment */}
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  <Layers className="w-4 h-4 inline mr-2" />
                  Embedding Deployment
                </label>
                <input 
                  type="text" 
                  value={config.embedding_deployment_name}
                  onChange={(e) => setConfig({...config, embedding_deployment_name: e.target.value})}
                  className="w-full px-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  placeholder="text-embedding-ada-002"
                />
                <p className="text-xs text-gray-400 mt-1">Optional: Embedding model deployment</p>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex flex-wrap gap-3 pt-4">
              <button 
                type="button" 
                onClick={testConnection} 
                disabled={isLoading}
                className="flex items-center px-6 py-3 bg-yellow-600 hover:bg-yellow-700 disabled:opacity-50 text-white rounded-xl transition-all duration-300 transform hover:scale-105"
              >
                {!isLoading && <Zap className="w-4 h-4 mr-2" />}
                {isLoading && <div className="loading-spinner mr-2"></div>}
                Test Connection
              </button>
              
              <button 
                type="submit" 
                disabled={isLoading}
                className="flex items-center px-6 py-3 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-xl transition-all duration-300 transform hover:scale-105"
              >
                {!isLoading && <Save className="w-4 h-4 mr-2" />}
                {isLoading && <div className="loading-spinner mr-2"></div>}
                Save Configuration
              </button>
              
              {currentConfig && (
                <button 
                  type="button" 
                  onClick={clearConfig} 
                  disabled={isLoading}
                  className="flex items-center px-6 py-3 bg-red-600 hover:bg-red-700 disabled:opacity-50 text-white rounded-xl transition-all duration-300 transform hover:scale-105"
                >
                  <Trash2 className="w-4 h-4 mr-2" />
                  Clear Config
                </button>
              )}
            </div>
          </form>
        </div>
      </div>

      <Notification notifications={notifications} onRemove={removeNotification} />
    </div>
  )
}

export default Config