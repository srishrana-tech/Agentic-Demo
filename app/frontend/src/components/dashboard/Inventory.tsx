import React from 'react';

// --- SVG Icons (Reused for consistency) ---
const ServerIcon: React.FC<{ size?: number; className?: string }> = ({ size = 24, className = "" }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width={size} height={size} viewBox="0 0 16 16" fill="currentColor" className={className}>
    <path d="M1.333 2.667C1.333 1.194 4.318 0 8 0s6.667 1.194 6.667 2.667V4c0 1.473-2.985 2.667-6.667 2.667S1.333 5.473 1.333 4V2.667z"/>
    <path d="M1.333 6.334v1c0 1.473 2.985 2.666 6.667 2.666s6.667-1.193 6.667-2.666v-1c0 1.473-2.985 2.667-6.667 2.667s-6.667-1.194-6.667-2.667z"/>
    <path d="M1.333 10.667v1c0 1.473 2.985 2.666 6.667 2.666s6.667-1.193 6.667-2.666v-1c0 1.473-2.985 2.667-6.667 2.667s-6.667-1.194-6.667-2.667z"/>
  </svg>
);

const ExternalLinkIcon: React.FC<{ size?: number; className?: string }> = ({ size = 20, className = "" }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width={size} height={size} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} className={className}>
    <path strokeLinecap="round" strokeLinejoin="round" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
  </svg>
);

const Inventory: React.FC = () => {
  // CONFIGURATION: Set your NetBox URL here
  const NETBOX_URL = "http://20.193.250.230:8000"; 

  const handleOpenNetbox = () => {
    window.open(NETBOX_URL, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="flex-1 h-full min-h-screen bg-slate-900 flex items-center justify-center p-6">
      
      {/* Main Card Container */}
      <div className="relative group max-w-md w-full">
        
        {/* Glow Effect behind the card */}
        <div className="absolute -inset-1 bg-gradient-to-r from-blue-600 to-indigo-600 rounded-2xl blur opacity-25 group-hover:opacity-50 transition duration-1000 group-hover:duration-200"></div>
        
        {/* Card Content */}
        <div className="relative px-8 py-10 bg-slate-800 ring-1 ring-white/10 rounded-2xl leading-none flex flex-col items-center text-center shadow-2xl">
          
          {/* Icon Badge */}
          <div className="mb-6 p-4 bg-slate-700/50 rounded-full ring-1 ring-white/10 group-hover:scale-110 transition-transform duration-300">
            <ServerIcon size={48} className="text-blue-400" />
          </div>

          {/* Title */}
          <h2 className="text-2xl font-bold text-white mb-2">
            NetBox Inventory
          </h2>

          {/* Description */}
          <p className="text-slate-400 mb-8 text-sm leading-relaxed">
            Manage devices, IP addresses, and cabling in the external NetBox Dashboard.
          </p>

          {/* Action Button */}
          <button 
            onClick={handleOpenNetbox}
            className="w-full group/btn flex items-center justify-center gap-3 bg-blue-600 hover:bg-blue-500 text-white font-semibold py-3 px-6 rounded-lg transition-all duration-200 transform hover:-translate-y-0.5 hover:shadow-lg active:translate-y-0"
          >
            <span>Open NetBox Dashboard</span>
            <ExternalLinkIcon className="text-blue-200 group-hover/btn:text-white transition-colors" />
          </button>

          {/* Footer Note */}
          <div className="mt-6 text-xs text-slate-500">
            Redirects to secure external Netbox Dashboard
          </div>
        </div>
      </div>
    </div>
  );
};

export default Inventory;