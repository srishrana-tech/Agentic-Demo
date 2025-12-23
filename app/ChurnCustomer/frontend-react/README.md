# AURA Frontend - React Version

This is the React conversion of the AURA (Agentic Unified Retention Assistant) frontend, originally built with HTML, Alpine.js, and Tailwind CSS.

## 🚀 Features

- **Modern React Architecture**: Built with React 18, React Router, and modern hooks
- **Responsive Design**: Tailwind CSS for beautiful, responsive UI
- **Authentication**: Complete auth flow with JWT tokens
- **Customer Analysis**: AI-powered churn prediction and analysis
- **Advanced Analytics**: Interactive dashboards with Plotly.js charts
- **Configuration Management**: Azure OpenAI setup and management
- **Real-time Notifications**: Toast notifications for user feedback

## 📁 Project Structure

```
frontend-react/
├── src/
│   ├── components/          # Reusable components
│   │   ├── Header.jsx
│   │   └── Notification.jsx
│   ├── hooks/              # Custom React hooks
│   │   ├── useAuth.jsx
│   │   └── useNotification.jsx
│   ├── pages/              # Page components
│   │   ├── Welcome.jsx
│   │   ├── Login.jsx
│   │   ├── CustomerAnalysis.jsx
│   │   ├── AdvancedAnalytics.jsx
│   │   ├── Config.jsx
│   │   └── About.jsx
│   ├── utils/              # Utility functions
│   ├── assets/             # Static assets
│   ├── App.jsx             # Main app component
│   ├── main.jsx            # Entry point
│   └── index.css           # Global styles
├── public/                 # Public assets
├── package.json
├── vite.config.js
├── tailwind.config.js
└── README.md
```

## 🛠 Installation & Setup

1. **Navigate to the React frontend directory:**
   ```bash
   cd frontend-react
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Start the development server:**
   ```bash
   npm run dev
   ```

4. **Build for production:**
   ```bash
   npm run build
   ```

## 🔧 Configuration

The React app is configured to proxy API requests to the backend server running on `http://localhost:8000`. This is set up in `vite.config.js`.

## 📱 Pages & Routes

- `/` - Welcome page with platform overview
- `/login` - Authentication (login/signup)
- `/analysis` - Customer risk analysis and churn prediction
- `/analytics` - Advanced analytics dashboard
- `/config` - Azure OpenAI configuration
- `/about` - About AURA and developer information

## 🎨 Key Components

### Authentication (`useAuth` hook)
- JWT token management
- Login/logout functionality
- Protected route handling
- Persistent authentication state

### Notifications (`useNotification` hook)
- Toast notification system
- Multiple notification types (success, error, warning, info)
- Auto-dismiss functionality

### Customer Analysis
- Real-time customer lookup
- AI-powered churn prediction
- Risk assessment visualization
- Personalized retention offers

### Advanced Analytics
- Interactive dashboard with multiple views
- Plotly.js charts and visualizations
- Real-time metrics and KPIs
- Campaign performance tracking

## 🔄 Migration from HTML/Alpine.js

This React version maintains all the functionality of the original HTML/Alpine.js frontend while providing:

- **Better State Management**: React hooks instead of Alpine.js reactive data
- **Component Reusability**: Modular React components
- **Type Safety**: Better development experience with modern tooling
- **Performance**: Optimized rendering and bundle splitting
- **Maintainability**: Cleaner code organization and separation of concerns

## 🌐 API Integration

The frontend communicates with the AURA backend API for:
- User authentication
- Customer data retrieval
- Churn analysis requests
- Azure OpenAI configuration
- Analytics data

## 🎯 Key Features Converted

1. **Alpine.js → React Hooks**: All reactive state management converted to React hooks
2. **Inline Scripts → Components**: Modular component architecture
3. **CDN Dependencies → npm packages**: Proper dependency management
4. **Manual DOM manipulation → React rendering**: Declarative UI updates
5. **Global state → Context API**: Centralized state management

## 🚀 Development

- **Hot Reload**: Instant updates during development
- **Modern Tooling**: Vite for fast builds and development
- **ESLint/Prettier**: Code quality and formatting (can be added)
- **Component DevTools**: React DevTools support

## 📦 Dependencies

- **React 18**: Core framework
- **React Router**: Client-side routing
- **Axios**: HTTP client for API calls
- **Lucide React**: Icon library
- **Plotly.js**: Interactive charts and graphs
- **Tailwind CSS**: Utility-first CSS framework
- **Vite**: Build tool and dev server

## 🔮 Future Enhancements

- TypeScript conversion for better type safety
- Unit tests with Jest/React Testing Library
- Storybook for component documentation
- PWA capabilities for offline support
- Real-time WebSocket integration
- Advanced error boundary handling

## 👨‍💻 Developer

**Devendra Kumar**  
Senior Functional Analyst, Cognizant Technology Solutions  
[LinkedIn](http://linkedin.com/in/devendra-kumar-5b29b2156)

---

This React conversion maintains the original design and functionality while providing a modern, maintainable, and scalable frontend architecture.