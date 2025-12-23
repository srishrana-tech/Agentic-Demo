import React, { useMemo, useState } from 'react';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';

// --- Data Imports ---
import {
  RAW_CUSTOMER_DATA,
  metrics,
  kpiMetrics,
  type customerRawinfo
} from '../../data/dashboard/customer_data';
// --- End Data Imports ---

// ============================
// GraphCard Component
// ============================
const GraphCard: React.FC<{ title?: string; dataKey?: string }> = ({
  title = 'Metric over time',
  dataKey = 'value',
}) => {
  const sampleData = useMemo(() => {
    const points = Array.from({ length: 10 }).map((_, i) => ({
      time: `${i + 1}m`,
      value: Math.round(20 + Math.sin(i / 2) * 10 + Math.random() * 6),
    }));

    const rawLast = (metrics as Record<string, number>)[dataKey];
    if (typeof rawLast === 'number') {
      points[points.length - 1].value = Number(
        rawLast.toFixed?.(0) ?? rawLast
      );
    }

    return points;
  }, [dataKey]);

  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-6 hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-white">{title}</h3>
        </div>
      </div>

      <div className="w-full h-[250px]">
        <ResponsiveContainer>
          <LineChart
            data={sampleData}
            margin={{ top: 10, right: 16, left: 0, bottom: 0 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#475569" />
            <XAxis dataKey="time" tick={{ fontSize: 12, fill: '#94a3b8' }} />
            <YAxis tick={{ fontSize: 12, fill: '#94a3b8' }} />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155' }}
              itemStyle={{ color: '#e2e8f0' }}
            />
            <Line
              type="monotone"
              dataKey="value"
              stroke="#4f46e5"
              strokeWidth={2}
              dot={{ r: 2 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};

// ============================
// CustomerTable Component
// ============================
const CustomerTable: React.FC<{ data: customerRawinfo[] }> = ({ data }) => {
  return (
    <div className="bg-slate-800 rounded-lg border border-slate-700 p-6 hover:shadow-md transition-shadow">
      <h3 className="text-lg font-semibold text-white mb-4">Customer Data</h3>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-700">
          <thead className="bg-slate-700">
            <tr>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Customer ID</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Region</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Plan Type</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">ARPU (INR)</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">Data (GB)</th>
              <th className="px-4 py-2 text-left text-sm font-semibold text-gray-300">NPS</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700">
            {data.map((customer: customerRawinfo) => (
              <tr key={customer.CustomerID} className="hover:bg-slate-700">
                <td className="px-4 py-2 text-sm text-gray-200">{customer.CustomerID}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{customer.Region}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{customer.PlanType}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{customer.ARPU_INR.toFixed(2)}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{customer.DataUsage_GB.toFixed(2)}</td>
                <td className="px-4 py-2 text-sm text-gray-200">{customer.NPS}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ============================
// Filters Component
// ============================
const Filters: React.FC<{
  regionFilter: string;
  setRegionFilter: (value: string) => void;
  planFilter: string;
  setPlanFilter: (value: string) => void;
  minArpuFilter: string;
  setMinArpuFilter: (value: string) => void;
  uniqueRegions: string[];
  uniquePlans: string[];
  resetFilters: () => void;
}> = ({
  regionFilter,
  setRegionFilter,
  planFilter,
  setPlanFilter,
  minArpuFilter,
  setMinArpuFilter,
  uniqueRegions,
  uniquePlans,
  resetFilters,
}) => {
  const ResetIcon = () => (
    <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
    </svg>
);
  return (
    <div className="bg-slate-800 p-6 rounded-lg border border-slate-700 shadow-sm">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-4">
            <h4 className="text-md font-semibold text-white mb-2 sm:mb-0">Filter Customer Data</h4>
            <button
                onClick={resetFilters}
                className="flex items-center px-3 py-1.5 text-sm font-medium text-gray-200 bg-slate-600 rounded-md hover:bg-slate-500 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-gray-400 transition-colors"
            >
                <ResetIcon />
                Reset Filters
            </button>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
                <label htmlFor="region-filter" className="block text-sm font-medium text-gray-400 mb-1">Region</label>
                <select
                    id="region-filter"
                    value={regionFilter}
                    onChange={(e) => setRegionFilter(e.target.value)}
                    className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white shadow-sm focus:border-blue-500 focus:ring-blue-500"
                >
                    <option value="">All Regions</option>
                    {uniqueRegions.map(region => <option key={region} value={region}>{region}</option>)}
                </select>
            </div>
            <div>
                <label htmlFor="plan-filter" className="block text-sm font-medium text-gray-400 mb-1">Plan Type</label>
                <select
                    id="plan-filter"
                    value={planFilter}
                    onChange={(e) => setPlanFilter(e.target.value)}
                    className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white shadow-sm focus:border-blue-500 focus:ring-blue-500"
                >
                    <option value="">All Plans</option>
                    {uniquePlans.map(plan => <option key={plan} value={plan}>{plan}</option>)}
                </select>
            </div>
            <div>
                <label htmlFor="arpu-filter" className="block text-sm font-medium text-gray-400 mb-1">Min ARPU (INR)</label>
                <input
                    type="number"
                    id="arpu-filter"
                    value={minArpuFilter}
                    onChange={(e) => setMinArpuFilter(e.target.value)}
                    placeholder="e.g., 500"
                    className="w-full text-sm rounded-md border-slate-600 bg-slate-700 text-white placeholder:text-gray-400 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                />
            </div>
        </div>
    </div>
  );
};


// ============================
// Main Customer Component
// ============================
const Customer: React.FC = () => {
  const [selectedMetric, setSelectedMetric] = useState<{ key: string; title: string } | null>(null);

  // State for filters
  const [regionFilter, setRegionFilter] = useState('');
  const [planFilter, setPlanFilter] = useState('');
  const [minArpuFilter, setMinArpuFilter] = useState('');

  const resetFilters = () => {
    setRegionFilter('');
    setPlanFilter('');
    setMinArpuFilter('');
  };

  // Memoized lists for filter dropdowns
  const uniqueRegions = useMemo(() => Array.from(new Set(RAW_CUSTOMER_DATA.map(c => c.Region))), []);
  const uniquePlans = useMemo(() => Array.from(new Set(RAW_CUSTOMER_DATA.map(c => c.PlanType))), []);

  // Apply filters to the data
  const filteredData = useMemo(() => {
    return RAW_CUSTOMER_DATA.filter(customer => {
      const regionMatch = regionFilter ? customer.Region === regionFilter : true;
      const planMatch = planFilter ? customer.PlanType === planFilter : true;
      const arpuMatch = minArpuFilter ? customer.ARPU_INR >= parseFloat(minArpuFilter) : true;
      return regionMatch && planMatch && arpuMatch;
    });
  }, [regionFilter, planFilter, minArpuFilter]);


  return (
    <div className="flex-1 overflow-y-auto bg-transparent p-6">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-white">Customer Dashboard</h2>
          <p className="text-gray-400">Customer metrics</p>
        </div>

        {/* KPI Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {kpiMetrics.map((card, index) => {
            const Icon = card.icon;
            const rawValue = (metrics as Record<string, number>)[card.key];
            const displayValue =
              rawValue === undefined || rawValue === null
                ? '—'
                : typeof rawValue === 'number'
                ? Number.isInteger(rawValue)
                  ? rawValue
                  : rawValue.toFixed(2)
                : String(rawValue);

            return (
              <div
                key={index}
                className="bg-slate-800 rounded-lg border border-slate-700 p-6 hover:shadow-md transition-shadow cursor-pointer"
                onClick={() => setSelectedMetric({ key: card.key, title: card.subtitle })}
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center gap-2">
                    <Icon size={20} className="text-gray-400" />
                    <span
                      className={`text-xs font-medium px-2 py-1 rounded-full text-white ${card.statusColor}`}
                    >
                      {card.label}
                    </span>
                  </div>
                </div>
                <div className="mb-1">
                  <div className="text-sm text-gray-400 mb-1">{card.subtitle}</div>
                  <div className="text-3xl font-bold text-white">
                    {displayValue}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Conditional rendering based on selectedMetric */}
        {selectedMetric ? (
          <>
            <div className="grid grid-cols-1 gap-6 mt-2">
              <GraphCard title={selectedMetric.title} dataKey={selectedMetric.key} />
              <Filters
                regionFilter={regionFilter}
                setRegionFilter={setRegionFilter}
                planFilter={planFilter}
                setPlanFilter={setPlanFilter}
                minArpuFilter={minArpuFilter}
                setMinArpuFilter={setMinArpuFilter}
                uniqueRegions={uniqueRegions}
                uniquePlans={uniquePlans}
                resetFilters={resetFilters}
              />
              <CustomerTable data={filteredData} />
            </div>
          </>
        ) : (
          <div className="mt-6 p-8 text-center bg-slate-800 rounded-lg border border-slate-700">
              <h3 className="text-lg font-medium text-white">Select a KPI card above</h3>
              <p className="text-sm text-gray-400">Click on a metric to view its detailed graph and data table.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default Customer;