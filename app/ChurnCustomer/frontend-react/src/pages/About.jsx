import { ArrowLeft, Home, Brain, Rocket, Cog, TrendingUp, CheckCircle, Cpu, BarChart, Linkedin } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

const About = () => {
  const navigate = useNavigate()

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
                <Brain className="w-7 h-7 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-white">About AURA</h1>
                <p className="text-sm text-gray-300">AI-Powered Customer Retention Platform</p>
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

      <div className="max-w-6xl mx-auto px-6 py-8">
        {/* Hero Section */}
        <div className="glass rounded-3xl p-8 mb-8 text-center card-hover">
          <div className="w-20 h-20 bg-gradient-to-r from-blue-500 to-purple-600 rounded-3xl flex items-center justify-center mx-auto mb-6">
            <Brain className="w-12 h-12 text-white" />
          </div>
          <h1 className="text-4xl font-bold text-white mb-4">AURA</h1>
          <p className="text-xl text-gray-300 mb-2">Agentic Unified Retention Assistant</p>
          <p className="text-gray-400">Revolutionizing Customer Retention with AI-Powered Intelligence</p>
        </div>

        {/* Content Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* Application Overview */}
          <div className="glass rounded-3xl p-8 card-hover">
            <div className="flex items-center mb-6">
              <div className="w-12 h-12 bg-blue-500/20 rounded-xl flex items-center justify-center mr-4">
                <Rocket className="w-6 h-6 text-blue-400" />
              </div>
              <h2 className="text-2xl font-bold text-white">What is AURA?</h2>
            </div>
            <p className="text-gray-300 mb-6 leading-relaxed">
              AURA is an advanced AI-powered customer retention platform designed specifically for telecom companies. 
              It leverages cutting-edge artificial intelligence and machine learning to predict customer churn, 
              generate personalized retention offers, and optimize customer lifetime value.
            </p>
            
            <div className="space-y-3">
              {[
                'Predictive Churn Analysis',
                'AI-Driven Retention Strategies',
                'Personalized Offer Generation',
                'Real-time Customer Intelligence',
                'Multi-Agent AI Architecture'
              ].map((feature, index) => (
                <div key={index} className="flex items-center text-gray-300">
                  <CheckCircle className="w-5 h-5 text-green-400 mr-3" />
                  <span>{feature}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Key Features */}
          <div className="glass rounded-3xl p-8 card-hover">
            <div className="flex items-center mb-6">
              <div className="w-12 h-12 bg-purple-500/20 rounded-xl flex items-center justify-center mr-4">
                <Cog className="w-6 h-6 text-purple-400" />
              </div>
              <h2 className="text-2xl font-bold text-white">Core Features</h2>
            </div>
            <p className="text-gray-300 mb-6 leading-relaxed">
              AURA employs a sophisticated multi-agent architecture powered by Azure OpenAI to deliver 
              comprehensive customer retention solutions:
            </p>
            
            <div className="space-y-3">
              {[
                { icon: Cpu, text: 'Churn Prediction Agent', color: 'text-blue-400' },
                { icon: Cpu, text: 'Offer Strategist Agent', color: 'text-blue-400' },
                { icon: Cpu, text: 'Negotiation Agent', color: 'text-blue-400' },
                { icon: Cpu, text: 'Feedback Analysis Agent', color: 'text-blue-400' },
                { icon: Cpu, text: 'Master Orchestrator Agent', color: 'text-blue-400' },
                { icon: BarChart, text: 'Advanced Analytics Dashboard', color: 'text-green-400' }
              ].map(({ icon: Icon, text, color }, index) => (
                <div key={index} className="flex items-center text-gray-300">
                  <Icon className={`w-5 h-5 ${color} mr-3`} />
                  <span>{text}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Business Benefits */}
        <div className="glass rounded-3xl p-8 mb-8 card-hover">
          <div className="flex items-center mb-6">
            <div className="w-12 h-12 bg-green-500/20 rounded-xl flex items-center justify-center mr-4">
              <TrendingUp className="w-6 h-6 text-green-400" />
            </div>
            <h2 className="text-2xl font-bold text-white">Business Benefits & ROI</h2>
          </div>
          <p className="text-gray-300 mb-6 leading-relaxed">
            AURA delivers measurable business impact through intelligent automation and data-driven decision making:
          </p>
          
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                title: 'Reduced Churn Rate',
                description: 'Up to 25% reduction in customer churn through predictive analytics and proactive intervention',
                color: 'blue'
              },
              {
                title: 'Increased Revenue Retention',
                description: 'Protect $2-5M annually in at-risk revenue through targeted retention campaigns',
                color: 'green'
              },
              {
                title: 'Operational Efficiency',
                description: '70% reduction in manual effort for customer analysis and offer generation',
                color: 'purple'
              },
              {
                title: 'Personalization at Scale',
                description: 'Generate thousands of personalized retention offers in minutes, not hours',
                color: 'yellow'
              },
              {
                title: 'Data-Driven Insights',
                description: 'Advanced analytics provide actionable insights for strategic decision making',
                color: 'indigo'
              },
              {
                title: 'Customer Experience',
                description: 'Improved customer satisfaction through proactive, personalized engagement',
                color: 'pink'
              }
            ].map((benefit, index) => (
              <div key={index} className={`bg-${benefit.color}-500/10 p-6 rounded-2xl border border-${benefit.color}-500/20`}>
                <h4 className="font-semibold text-white mb-2">{benefit.title}</h4>
                <p className="text-gray-300 text-sm">{benefit.description}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Statistics */}
        <div className="glass rounded-3xl p-8 mb-8 card-hover">
          <div className="flex items-center mb-6">
            <div className="w-12 h-12 bg-yellow-500/20 rounded-xl flex items-center justify-center mr-4">
              <BarChart className="w-6 h-6 text-yellow-400" />
            </div>
            <h2 className="text-2xl font-bold text-white">Platform Statistics</h2>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            {[
              { value: '5', label: 'AI Agents', color: 'text-blue-400' },
              { value: '15+', label: 'AI Tools', color: 'text-green-400' },
              { value: '95%', label: 'Accuracy Rate', color: 'text-purple-400' },
              { value: '24/7', label: 'Availability', color: 'text-yellow-400' }
            ].map((stat, index) => (
              <div key={index} className="text-center">
                <div className={`text-3xl font-bold ${stat.color} mb-2`}>{stat.value}</div>
                <div className="text-gray-300 text-sm">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Developer Information */}
        <div className="glass rounded-3xl p-8 card-hover">
          <div className="text-center">
            <div className="w-32 h-32 mx-auto mb-6 rounded-full overflow-hidden border-4 border-blue-500/30">
              <div className="w-full h-full bg-gradient-to-r from-blue-500 to-purple-600 flex items-center justify-center">
                <span className="text-3xl font-bold text-white">DK</span>
              </div>
            </div>
            
            <h2 className="text-3xl font-bold text-white mb-2">Devendra Kumar</h2>
            <div className="text-xl text-blue-400 font-semibold mb-1">Senior Functional Analyst</div>
            <div className="text-gray-300 mb-6">Cognizant Technology Solutions</div>
            
            <p className="text-gray-300 leading-relaxed mb-6 max-w-3xl mx-auto">
              A passionate AI architect and senior functional analyst specializing in Generative AI and enterprise solution development. 
              With extensive experience in designing and implementing AI-powered platforms, Devendra has developed the AURA 
              to revolutionize customer retention strategies in the telecommunications industry.
            </p>
            
            {/* LinkedIn Profile */}
            <div className="mb-8">
              <a 
                href="http://linkedin.com/in/devendra-kumar-5b29b2156" 
                target="_blank" 
                rel="noopener noreferrer"
                className="inline-flex items-center px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-xl transition-all duration-300 transform hover:scale-105"
              >
                <Linkedin className="w-5 h-5 mr-2" />
                Connect on LinkedIn
              </a>
            </div>
            
            <div className="flex flex-wrap justify-center gap-3 mb-8">
              {[
                'Generative AI', 'Azure OpenAI', 'LangChain', 'Python', 
                'FastAPI', 'Machine Learning', 'System Architecture'
              ].map((skill, index) => (
                <span key={index} className="px-4 py-2 bg-blue-500/20 text-blue-300 rounded-full text-sm border border-blue-500/30">
                  {skill}
                </span>
              ))}
            </div>
            
            <div>
              <h4 className="text-lg font-semibold text-white mb-4">Technology Expertise</h4>
              <div className="flex justify-center gap-4 flex-wrap">
                {[
                  { icon: Cpu, title: 'Python', color: 'blue' },
                  { icon: Brain, title: 'AI/ML', color: 'purple' },
                  { icon: Cog, title: 'Cloud Computing', color: 'green' },
                  { icon: BarChart, title: 'API Development', color: 'yellow' },
                  { icon: TrendingUp, title: 'Data Analytics', color: 'pink' },
                  { icon: Rocket, title: 'Enterprise Architecture', color: 'indigo' }
                ].map(({ icon: Icon, title, color }, index) => (
                  <div 
                    key={index}
                    className={`w-12 h-12 bg-${color}-500/20 rounded-xl flex items-center justify-center transition-all hover:bg-${color}-500/30`} 
                    title={title}
                  >
                    <Icon className={`w-6 h-6 text-${color}-400`} />
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default About