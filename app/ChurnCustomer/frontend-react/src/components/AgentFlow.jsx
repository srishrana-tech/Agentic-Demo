import { useCallback } from 'react'
import ReactFlow, { 
  MiniMap, 
  Controls, 
  Background, 
  useNodesState, 
  useEdgesState,
  addEdge 
} from 'reactflow'
import 'reactflow/dist/style.css'

const initialNodes = [
  {
    id: '1',
    type: 'default',
    position: { x: 250, y: 25 },
    data: { label: 'Multi Agent Orchestrator' },
    style: { background: '#3b82f6', color: 'white', border: '1px solid #1e40af' }
  },
  {
    id: '2',
    type: 'default',
    position: { x: 100, y: 125 },
    data: { label: 'Churn Predictor' },
    style: { background: '#ef4444', color: 'white', border: '1px solid #dc2626' }
  },
  {
    id: '3',
    type: 'default',
    position: { x: 250, y: 125 },
    data: { label: 'Offer Strategist' },
    style: { background: '#10b981', color: 'white', border: '1px solid #059669' }
  },
  {
    id: '4',
    type: 'default',
    position: { x: 400, y: 125 },
    data: { label: 'Explainer Agent' },
    style: { background: '#8b5cf6', color: 'white', border: '1px solid #7c3aed' }
  },
  {
    id: '5',
    type: 'default',
    position: { x: 250, y: 225 },
    data: { label: 'Customer Data' },
    style: { background: '#f59e0b', color: 'white', border: '1px solid #d97706' }
  }
]

const initialEdges = [
  { id: 'e1-2', source: '1', target: '2', animated: true },
  { id: 'e1-3', source: '1', target: '3', animated: true },
  { id: 'e1-4', source: '1', target: '4', animated: true },
  { id: 'e5-1', source: '5', target: '1', animated: true }
]

const AgentFlow = () => {
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)

  const onConnect = useCallback(
    (params) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  )

  return (
    <div style={{ width: '100%', height: '400px' }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
      >
        <Controls />
        <MiniMap />
        <Background variant="dots" gap={12} size={1} />
      </ReactFlow>
    </div>
  )
}

export default AgentFlow