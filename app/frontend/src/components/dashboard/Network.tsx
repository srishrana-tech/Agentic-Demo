/* eslint-disable react-refresh/only-export-components */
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
import {
  Activity,
  Wifi,
  AlertTriangle,
  CheckCircle,
  BarChart2,
  Smartphone
} from 'lucide-react';

// --- Configuration for KPI Cards ---
const KPI_CONFIG = [
    { key: 'Throughput_Mbps', label: 'Throughput', subtitle: 'Avg Mbps', icon: Activity, statusColor: 'bg-green-500' },
    { key: 'Latency_ms', label: 'Latency', subtitle: 'Avg ms', icon: Wifi, statusColor: 'bg-blue-500' },
    { key: 'Call_Drop_Rate_Percent', label: 'Drop Rate', subtitle: 'Avg %', icon: AlertTriangle, statusColor: 'bg-red-500' },
    { key: 'Handover_Success_Rate_Percent', label: 'Handover', subtitle: 'Success %', icon: CheckCircle, statusColor: 'bg-green-500' },
    { key: 'PRB_Utilization_Percent', label: 'PRB Util', subtitle: 'Avg %', icon: BarChart2, statusColor: 'bg-yellow-500' },
    { key: 'RRC_Success_Rate_Percent', label: 'RRC', subtitle: 'Success %', icon: Smartphone, statusColor: 'bg-purple-500' },
];

// --- Types ---
interface PerfRow {
    timestamp: number | string;
    node: string;
    Site_ID: string;
    Throughput_Mbps: number;
    Latency_ms: number;
    Call_Drop_Rate_Percent: number;
    Handover_Success_Rate_Percent: number;
    PRB_Utilization_Percent: number;
    RRC_Success_Rate_Percent: number;
    [key: string]: number | string;
}

// ============================
// GraphCard Component
// ============================
const GraphCard: React.FC<{ title: string; dataKey: string; history: PerfRow[] }> = ({
  title,
  dataKey,
  history
}) => {
  // Transform history rows into graph points
  const graphData = useMemo(() => {
    const groupedByTime: Record<string, { sum: number; count: number }> = {};

    history.forEach(row => {
        const date = new Date(typeof row.timestamp === 'number' ? row.timestamp * 1000 : row.timestamp);
        const timeStr = date.toLocaleTimeString([], { hour12: false });

        if (!groupedByTime[timeStr]) groupedByTime[timeStr] = { sum: 0, count: 0 };
        groupedByTime[timeStr].sum += Number(row[dataKey] || 0);
        groupedByTime[timeStr].count += 1;
    });

    return Object.keys(groupedByTime).map(time => ({
        time,
        value: parseFloat((groupedByTime[time].sum / groupedByTime[time].count).toFixed(2))
    })).slice(-20);
  }, [history, dataKey]);

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-6 hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-white">{title}</h3>
        </div>
      </div>
      <div className="w-full h-[250px]">
        <ResponsiveContainer>
          <LineChart data={graphData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#475569" />
            <XAxis dataKey="time" tick={{ fontSize: 12, fill: '#94a3b8' }} />
            <YAxis domain={['auto', 'auto']} tick={{ fontSize: 12, fill: '#94a3b8' }} />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155' }}
              itemStyle={{ color: '#e2e8f0' }}
            />
            <Line type="monotone" dataKey="value" stroke="#4f46e5" strokeWidth={2} dot={{ r: 2 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

// ============================
// NetworkDataTable Component
// ============================
const NetworkDataTable: React.FC<{ data: PerfRow[] }> = ({ data }) => {
  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-6 hover:shadow-md transition-shadow">
      <h3 className="text-lg font-semibold text-white mb-4">Live Network Element Data</h3>
      <div className="overflow-x-auto max-h-[400px] scrollbar-thin scrollbar-thumb-slate-600">
        <table className="min-w-full divide-y divide-slate-700">
          <thead className="bg-slate-700 sticky top-0 z-10">
            <tr>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Network Element</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Site ID</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Throughput</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Latency</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Drop Rate</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Handover</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">PRB Util</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">RRC</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {data.map((node, idx) => (
              <tr key={`${node.node}-${idx}`} className="hover:bg-slate-700">
                <td className="px-4 py-2 text-sm text-gray-200">{node.node}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{node.Site_ID}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{Number(node.Throughput_Mbps).toFixed(2)}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{Number(node.Latency_ms).toFixed(2)}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{Number(node.Call_Drop_Rate_Percent).toFixed(2)}%</td>
                <td className="px-4 py-2 text-sm text-gray-200">{Number(node.Handover_Success_Rate_Percent).toFixed(2)}%</td>
                <td className="px-4 py-2 text-sm text-gray-200">{Number(node.PRB_Utilization_Percent).toFixed(2)}%</td>
                <td className="px-4 py-2 text-sm text-gray-200">{Number(node.RRC_Success_Rate_Percent).toFixed(2)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ============================
// Main Network Performance Component
// ============================
const Network_performance: React.FC = () => {
  const [selectedMetric, setSelectedMetric] = useState<{ key: string; title: string } | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [connectionError, setConnectionError] = useState<string | null>(null);

  // State for Data
  const [liveData, setLiveData] = useState<PerfRow[]>([]);
  const [dataHistory, setDataHistory] = useState<PerfRow[]>([]);

  // State for filters
  const [siteIdFilter, setSiteIdFilter] = useState('');
  const [minThroughputFilter, setMinThroughputFilter] = useState('');
  const [maxLatencyFilter, setMaxLatencyFilter] = useState('');

  // --- WebSocket Connection Logic ---
  // ... inside Network_performance component

  // --- WebSocket Connection Logic ---
  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimeout: NodeJS.Timeout;

    const connect = () => {
      // ✅ Port 9200 matches your wscat output
      ws = new WebSocket('ws://localhost:9200/ws/performance?interval=2&mode=tick');

      ws.onopen = () => {
        console.log('✅ Connected to Performance WebSocket');
        setIsConnected(true);
        setConnectionError(null);
      };

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          if (['perf.initial', 'perf.tick', 'perf.poll', 'perf.append'].includes(message.event)) {
            if (message.rows && Array.isArray(message.rows)) {
              
              // 🛠️ FIX: Normalize the data keys here!
              // We map snake_case (backend) -> PascalCase (frontend)
              const normalizedRows = message.rows.map((row: any) => ({
                timestamp: row.timestamp || new Date().toISOString(),
                node: row.node,
                Site_ID: row.site_id, // Map site_id -> Site_ID
                
                // Map Metrics
                Throughput_Mbps: row.throughput_mbps,
                Latency_ms: row.latency_ms,
                Call_Drop_Rate_Percent: row.cdr_percent,
                Handover_Success_Rate_Percent: row.ho_succ_percent,
                PRB_Utilization_Percent: row.prb_util_percent,
                
                // Calculate RRC Metric (Backend sends raw counts, we need %)
                RRC_Success_Rate_Percent: row.rrc_attempts > 0 
                    ? (row.rrc_success / row.rrc_attempts) * 100 
                    : 0
              }));

              setLiveData(normalizedRows);
              setDataHistory(prev => {
                 const combined = [...prev, ...normalizedRows];
                 return combined.slice(-2000); 
              });
            }
          }
        } catch (err) {
          console.error('❌ Error parsing WS message:', err);
        }
      };

      ws.onclose = (event) => {
        console.log(`⚠️ WebSocket Closed. Code: ${event.code}`);
        setIsConnected(false);
        reconnectTimeout = setTimeout(() => {
            console.log('🔄 Attempting to reconnect...');
            connect();
        }, 3000);
      };

      ws.onerror = (error) => {
        console.error('❌ WebSocket Error:', error);
        setConnectionError("Connection Failed");
        ws?.close();
      };
    };

    connect();

    return () => {
      if (ws) ws.close();
      clearTimeout(reconnectTimeout);
    };
  }, []);
    
        

  // --- Calculate Aggregate Metrics for Cards ---
  const aggregatedMetrics = useMemo(() => {
    if (liveData.length === 0) return {};
    const sums: Record<string, number> = {};
    liveData.forEach(row => {
        KPI_CONFIG.forEach(config => {
            if (!sums[config.key]) sums[config.key] = 0;
            sums[config.key] += Number(row[config.key] || 0);
        });
    });
    const averages: Record<string, number> = {};
    KPI_CONFIG.forEach(config => {
        averages[config.key] = sums[config.key] / liveData.length;
    });
    return averages;
  }, [liveData]);

  // --- Filters ---
  const resetFilters = () => {
    setSiteIdFilter('');
    setMinThroughputFilter('');
    setMaxLatencyFilter('');
  };

  const filteredData = useMemo(() => {
    return liveData.filter(node => {
        const siteIdMatch = siteIdFilter ? node.Site_ID?.toLowerCase().includes(siteIdFilter.toLowerCase()) : true;
        const throughputMatch = minThroughputFilter ? node.Throughput_Mbps >= parseFloat(minThroughputFilter) : true;
        const latencyMatch = maxLatencyFilter ? node.Latency_ms <= parseFloat(maxLatencyFilter) : true;
        return siteIdMatch && throughputMatch && latencyMatch;
    });
  }, [liveData, siteIdFilter, minThroughputFilter, maxLatencyFilter]);

  const ResetIcon = () => (
    <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
    </svg>
  );

  return (
    <div className="flex-1 overflow-y-auto bg-transparent p-6">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6 flex justify-between items-end">
          <div>
            <h2 className="text-2xl font-bold text-white">Network Performance Dashboard</h2>
            <p className="text-gray-400 text-sm mt-1">
                {isConnected
                    ? <span className="text-green-400 flex items-center gap-2">
                        <span className="relative flex h-3 w-3">
                          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
                          <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
                        </span>
                        Live Stream Active
                      </span>
                    : <span className="text-red-400 flex items-center gap-1">
                        ● {connectionError || "Connecting..."}
                      </span>}
            </p>
          </div>
        </div>

        {/* KPI Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-6 gap-4">
          {KPI_CONFIG.map((card, index) => {
            const Icon = card.icon;
            const rawValue = aggregatedMetrics[card.key];
            const displayValue = rawValue === undefined ? '—' : rawValue.toFixed(2);

            return (
              <div
                key={index}
                className={`bg-slate-800 rounded-lg border p-6 hover:shadow-md transition-shadow cursor-pointer ${
                    selectedMetric?.key === card.key ? 'border-blue-500 ring-1 ring-blue-500' : 'border-slate-700'
                }`}
                onClick={() => setSelectedMetric({ key: card.key, title: card.label })}
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <Icon size={20} className="text-gray-400" />
                    <span className={`text-xs font-medium px-2 py-1 rounded-full text-white ${card.statusColor}`}>
                      {card.label}
                    </span>
                  </div>
                </div>
                <div className="mb-1">
                  <div className="text-sm text-gray-400 mb-1">{card.subtitle}</div>
                  <div className="text-3xl font-bold text-white">{displayValue}</div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Details Section */}
        {selectedMetric ? (
          <>
            <div className="grid grid-cols-1 gap-6 mt-6">
              <GraphCard
                title={`${selectedMetric.title} (Network Average)`}
                dataKey={selectedMetric.key}
                history={dataHistory}
              />

              {/* Filters */}
              <div className="bg-slate-800 p-6 rounded-lg border border-slate-700 shadow-sm">
                  <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-4">
                      <h4 className="text-md font-semibold text-white mb-2 sm:mb-0">Filter Live Data</h4>
                      <button
                          onClick={resetFilters}
                          className="flex items-center px-3 py-1.5 text-sm font-medium text-gray-200 bg-slate-600 rounded-md hover:bg-slate-500 focus:outline-none transition-colors"
                      >
                          <ResetIcon />
                          Reset Filters
                      </button>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      <div>
                          <label className="block text-sm font-medium text-gray-400 mb-1">Site ID</label>
                          <input
                              type="text"
                              value={siteIdFilter}
                              onChange={(e) => setSiteIdFilter(e.target.value)}
                              placeholder="e.g., SITE-101"
                              className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white placeholder:text-gray-400 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                          />
                      </div>
                      <div>
                          <label className="block text-sm font-medium text-gray-400 mb-1">Min Throughput (Mbps)</label>
                          <input
                              type="number"
                              value={minThroughputFilter}
                              onChange={(e) => setMinThroughputFilter(e.target.value)}
                              placeholder="e.g., 50"
                              className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white placeholder:text-gray-400 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                          />
                      </div>
                      <div>
                          <label className="block text-sm font-medium text-gray-400 mb-1">Max Latency (ms)</label>
                          <input
                              type="number"
                              value={maxLatencyFilter}
                              onChange={(e) => setMaxLatencyFilter(e.target.value)}
                              placeholder="e.g., 30"
                              className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white placeholder:text-gray-400 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                          />
                      </div>
                  </div>
              </div>

              <NetworkDataTable data={filteredData}/>
            </div>
          </>
        ) : (
          <div className="mt-6 p-8 text-center bg-slate-800 rounded-lg border border-slate-700">
              <h3 className="text-lg font-medium text-white">Select a KPI card above</h3>
              <p className="text-sm text-gray-400">Click on a metric to view real-time graph and data.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Network_performance;