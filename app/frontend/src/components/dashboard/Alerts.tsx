import React, { useMemo, useState, useEffect } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { AlertTriangle, CheckCircle, Activity, Server } from 'lucide-react';

// --- Types ---

export interface Alarm {
  Alarm_ID: string;
  Severity: 'Critical' | 'Major' | 'Minor' | 'Warning' | 'Info';
  Alarm_Type: string;
  Network_Element: string;
  Site_ID?: string;
  Status: string;
  Timestamp: string;
  Description?: string;
  IP_Address?: string;
}

// --- Graph Component ---

const GraphCard: React.FC<{ title?: string; value: number; color?: string }> = ({
  title = 'Metric over time',
  value,
  color = '#4f46e5'
}) => {
  const [history, setHistory] = useState<{ time: string; value: number }[]>(() => {
    const now = Date.now();
    return Array.from({ length: 15 }).map((_, i) => ({
      time: new Date(now - (14 - i) * 5000).toLocaleTimeString(),
      value: value
    }));
  });

  useEffect(() => {
    const now = new Date();
    const timeLabel = now.toLocaleTimeString();

    setHistory(prev => {
      const newEntry = { time: timeLabel, value: value };
      const newHistory = [...prev, newEntry];
      if (newHistory.length > 15) return newHistory.slice(newHistory.length - 15);
      return newHistory;
    });
  }, [value]);

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-6 hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-white">{title}</h3>
      </div>
      <div className="w-full h-64">
        <ResponsiveContainer>
          <LineChart data={history} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#475569" />
            <XAxis dataKey="time" tick={{ fontSize: 12, fill: '#94a3b8' }} interval="preserveStartEnd" />
            <YAxis tick={{ fontSize: 12, fill: '#94a3b8' }} domain={['auto', 'auto']} />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155' }}
              itemStyle={{ color: '#e2e8f0' }}
              labelStyle={{ color: '#94a3b8' }}
            />
            <Line
              type="monotone"
              dataKey="value"
              stroke={color}
              strokeWidth={3}
              dot={false}
              activeDot={{ r: 6, strokeWidth: 0 }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

// --- Table Component ---

const AlarmsTable: React.FC<{ data: Alarm[] }> = ({ data }) => {
  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-6 hover:shadow-md transition-shadow">
      <h3 className="text-lg font-semibold text-white mb-4">Active Alerts ({data.length})</h3>
      <div className="overflow-x-auto max-h-[500px] overflow-y-auto scrollbar-thin scrollbar-thumb-slate-600">
        <table className="min-w-full divide-y divide-slate-700">
          <thead className="bg-slate-700 sticky top-0 z-10">
            <tr>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">ID</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Time</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Severity</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Type</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Node</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Description</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {data.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-500">No active alarms...</td></tr>
            ) : (
              data.map((alert, idx) => (
                <tr key={alert.Alarm_ID || idx} className="hover:bg-slate-700">
                  <td className="px-4 py-2 text-sm text-gray-400">{alert.Alarm_ID}</td>
                  <td className="px-4 py-2 text-sm text-gray-400 whitespace-nowrap">
                    {alert.Timestamp.split(' ')[1] || alert.Timestamp}
                  </td>
                  <td className={`px-4 py-2 text-sm font-medium ${alert.Severity === 'Critical' ? 'text-red-500' :
                      alert.Severity === 'Major' ? 'text-orange-500' :
                        alert.Severity === 'Warning' ? 'text-yellow-500' : 'text-blue-500'
                    }`}
                  >
                    {alert.Severity}
                  </td>
                  <td className="px-4 py-2 text-sm text-gray-200">{alert.Alarm_Type}</td>
                  <td className="px-4 py-2 text-sm text-gray-200">{alert.Network_Element}</td>
                  <td className="px-4 py-2 text-sm text-gray-200 truncate max-w-xs" title={alert.Description}>
                    {alert.Description || '-'}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// --- Filters Component ---

const Filters: React.FC<{
  severityFilter: string;
  setSeverityFilter: (value: string) => void;
  alarmTypeFilter: string;
  setAlarmTypeFilter: (value: string) => void;
  uniqueSeverities: string[];
  uniqueAlarmTypes: string[];
  resetFilters: () => void;
}> = ({
  severityFilter,
  setSeverityFilter,
  alarmTypeFilter,
  setAlarmTypeFilter,
  uniqueSeverities,
  uniqueAlarmTypes,
  resetFilters,
}) => {
    return (
      <div className="bg-slate-800 p-6 rounded-lg border border-slate-700 shadow-sm mb-6">
        <div className="flex flex-col sm:flex-row items-center justify-between mb-4">
          <h4 className="text-md font-semibold text-white">Filter Active Alerts</h4>
          <button onClick={resetFilters} className="text-sm text-blue-400 hover:text-blue-300">
            Reset Filters
          </button>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white p-2"
          >
            <option value="">All Severities</option>
            {uniqueSeverities.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          <select
            value={alarmTypeFilter}
            onChange={(e) => setAlarmTypeFilter(e.target.value)}
            className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white p-2"
          >
            <option value="">All Types</option>
            {uniqueAlarmTypes.map(t => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>
      </div>
    );
  };

// ============================
// Main Alerts Component
// ============================

const Alerts: React.FC = () => {
  const [alarms, setAlarms] = useState<Alarm[]>([]);
  const [lastMessage, setLastMessage] = useState<string>("");

  // UI State
  const [selectedMetricKey, setSelectedMetricKey] = useState<string>('total_alarms');
  const [severityFilter, setSeverityFilter] = useState('');
  const [alarmTypeFilter, setAlarmTypeFilter] = useState('');

  // WebSocket Connection Logic (Robust Version, but silent UI)
  useEffect(() => {
    const wsUrl = 'http://localhost:9200/ws/notifications';
    let socket: WebSocket | null = null;
    let reconnectTimer: NodeJS.Timeout;
    let isMounted = true;

    const connect = () => {
      if (socket?.readyState === WebSocket.OPEN || socket?.readyState === WebSocket.CONNECTING) return;

      socket = new WebSocket(wsUrl);

      socket.onopen = () => {
        if (isMounted) {
          clearTimeout(reconnectTimer);
        }
      };

      socket.onmessage = (event) => {
        if (!isMounted) return;
        try {
          const rawData = JSON.parse(event.data);
          setLastMessage(new Date().toLocaleTimeString());

          // Filter for Alarm-like objects
          const isAlarm =
            rawData.Alarm_ID ||
            rawData.Severity ||
            rawData.type === 'INCIDENT' ||
            rawData.type === 'ALARM' ||
            rawData.type === 'SIMULATOR_START';

          if (isAlarm) {
            const newAlarm: Alarm = {
              Alarm_ID: rawData.Alarm_ID || rawData.id || `new-${Date.now()}`,
              Severity: rawData.Severity || rawData.severity || 'Info',
              Alarm_Type: rawData.Alarm_Type || rawData.alarm_type || rawData.type || 'General',
              Network_Element: rawData.Network_Element || rawData.source || rawData.node || 'Unknown',
              Site_ID: rawData.Site_ID || 'Unknown',
              Status: rawData.Status || 'Active',
              Timestamp: rawData.Timestamp || new Date().toISOString().replace('T', ' ').split('.')[0],
              Description: rawData.Description || rawData.message || ''
            };

            setAlarms((prev) => [newAlarm, ...prev].slice(0, 500));
          }
        } catch (err) {
          // Ignore parse errors
        }
      };

      socket.onclose = (event) => {
        if (isMounted && event.code !== 1000) {
          reconnectTimer = setTimeout(connect, 3000);
        }
      };
    };

    connect();

    return () => {
      isMounted = false;
      clearTimeout(reconnectTimer);
      if (socket) socket.close(1000, "Component Unmounting");
    };
  }, []);

  // Metrics Calculation
  const metrics = useMemo(() => {
    return {
      total_alarms: alarms.length,
      critical_alarms: alarms.filter(a => a.Severity === 'Critical').length,
      major_alarms: alarms.filter(a => a.Severity === 'Major').length,
      warning_alarms: alarms.filter(a => a.Severity === 'Warning').length,
      minor_alarms: alarms.filter(a => a.Severity === 'Minor').length
    };
  }, [alarms]);

  // KPI Config
  const kpiCards = [
    {
      key: 'total_alarms',
      label: 'Total Active',
      icon: Activity,
      color: 'text-blue-500',
      bg: 'bg-blue-500/10',
      hex: '#3b82f6'
    },
    {
      key: 'critical_alarms',
      label: 'Critical',
      icon: AlertTriangle,
      color: 'text-red-500',
      bg: 'bg-red-500/10',
      hex: '#ef4444'
    },
    {
      key: 'major_alarms',
      label: 'Major',
      icon: Server,
      color: 'text-orange-500',
      bg: 'bg-orange-500/10',
      hex: '#f97316'
    },
    {
      key: 'warning_alarms',
      label: 'Warnings',
      icon: CheckCircle,
      color: 'text-yellow-500',
      bg: 'bg-yellow-500/10',
      hex: '#eab308'
    },
    {
      key: 'minor_alarms',
      label: 'Minor',
      icon: Server,
      color: 'text-green-500',
      bg: 'bg-green-500/10',
      hex: '#f97316'
    },


  ];

  // Filters
  const uniqueSeverities = useMemo(() => Array.from(new Set(alarms.map(a => a.Severity))), [alarms]);
  const uniqueAlarmTypes = useMemo(() => Array.from(new Set(alarms.map(a => a.Alarm_Type))), [alarms]);

  const filteredData = useMemo(() => {
    return alarms.filter(alert => {
      const sevMatch = severityFilter ? alert.Severity === severityFilter : true;
      const typeMatch = alarmTypeFilter ? alert.Alarm_Type === alarmTypeFilter : true;
      return sevMatch && typeMatch;
    });
  }, [alarms, severityFilter, alarmTypeFilter]);

  const currentMetricValue = (metrics as any)[selectedMetricKey] || 0;
  const currentKPI = kpiCards.find(k => k.key === selectedMetricKey);
  const currentMetricTitle = currentKPI?.label || 'Metric';
  const currentMetricHex = currentKPI?.hex || '#3b82f6';

  return (
    <div className="flex-1 overflow-y-auto bg-transparent p-6">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div>
            <h2 className="text-2xl font-bold text-white">Real-time Incidents</h2>
            {/* Removed the connection status badge, kept only last update time if available */}
            <div className="flex items-center gap-3 text-sm mt-1">
              {lastMessage && <span className="text-gray-500">Last update: {lastMessage}</span>}
            </div>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {kpiCards.map((card) => {
            const Icon = card.icon;
            const value = (metrics as any)[card.key];
            const isSelected = selectedMetricKey === card.key;

            return (
              <div
                key={card.key}
                onClick={() => setSelectedMetricKey(card.key)}
                className={`
                  bg-slate-800 rounded-lg border p-6 cursor-pointer transition-all
                  ${isSelected ? 'border-blue-500 ring-1 ring-blue-500' : 'border-slate-700 hover:border-slate-600'}
                `}
              >
                <div className="flex items-start justify-between mb-2">
                  <div className={`p-2 rounded-lg ${card.bg}`}>
                    <Icon size={20} className={card.color} />
                  </div>
                  {card.key === 'critical_alarms' && value > 0 && (
                    <span className="animate-pulse w-2 h-2 bg-red-500 rounded-full"></span>
                  )}
                </div>
                <div className="text-3xl font-bold text-white mb-1">{value}</div>
                <div className="text-sm text-gray-400">{card.label}</div>
              </div>
            );
          })}
        </div>

        <div className="grid grid-cols-1 gap-6">
          {/* Dynamic Graph */}
          <GraphCard
            title={`Live Trend: ${currentMetricTitle}`}
            value={currentMetricValue}
            color={currentMetricHex}
          />

          {/* Filters & Table */}
          <Filters
            severityFilter={severityFilter}
            setSeverityFilter={setSeverityFilter}
            alarmTypeFilter={alarmTypeFilter}
            setAlarmTypeFilter={setAlarmTypeFilter}
            uniqueSeverities={uniqueSeverities}
            uniqueAlarmTypes={uniqueAlarmTypes}
            resetFilters={() => { setSeverityFilter(''); setAlarmTypeFilter(''); }}
          />
          <AlarmsTable data={filteredData} />
        </div>
      </div>
    </div>
  );
};

export default Alerts;