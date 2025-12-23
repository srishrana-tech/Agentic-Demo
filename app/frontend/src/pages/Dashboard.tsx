import { useState } from 'react';
import { Network, AlertTriangle, Package, Users, BrainCircuit } from 'lucide-react';
import DashboardSidebar from '../components/DashboardSidebar';
import Network_performance from '../components/dashboard/Network';
import Inventory from '../components/dashboard/Inventory';
import Customer from '../components/dashboard/Customer';
import Alerts from '../components/dashboard/Alerts';
import Index from './Index';


const Dashboard = () => {
  const [selectedPage, setSelectedPage] = useState('network_performance');

  const menuItems = [
    {
      id: 'network_performance',
      name: 'Network',
      icon: <Network size={20} />,
    },
    {
      id: 'alarms',
      name: 'Alarms',
      icon: <AlertTriangle size={20} />,
    },
    {
      id: 'inventory',
      name: 'Inventory',
      icon: <Package size={20} />,
    },
    {
      id: 'customer',
      name: 'Customer',
      icon: <Users size={20} />,
    },
    {
      id : 'Index',
      name: 'X-agentic',
      icon: <BrainCircuit size={20} />,
    }
  ];

  return (
    // Set the base gradient for the entire Dashboard background
    <div className="flex h-screen bg-linear-to-br from-slate-900 to-black">
      {/* Modern Sidebar */}
      <DashboardSidebar
        items={menuItems}
        selectedItem={selectedPage}
        onSelectItem={setSelectedPage}
        title="Dashboard"
      />

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden bg-gradient-to-br from-slate-900 via-slate-800 to-black">
        {/* Dashboard Content */}
        <div className="flex-1 overflow-y-auto p-6">
          <div className="max-w-7xl">
            {selectedPage === 'network_performance' && <Network_performance />}
            {selectedPage === 'alarms' && <Alerts />}
            {selectedPage === 'inventory' && <Inventory />}
            {selectedPage === 'customer' && <Customer />}
            {selectedPage === 'Index' && <Index/>}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;