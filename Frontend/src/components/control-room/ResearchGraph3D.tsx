'use client';

import React, { Component, Suspense, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Html, OrbitControls, QuadraticBezierLine } from '@react-three/drei';
import * as THREE from 'three';
import { AgentNode, PipelineStage } from '@/types/research';

export type GraphProps = {
  agents: AgentNode[];
  currentStage: PipelineStage;
  selectedAgentId: string | null;
  onSelectAgent: (id: string) => void;
};

type NodeCategory = 'orchestrator' | 'specialist' | 'critic' | 'synthesis';

type GraphNode = {
  id: string;
  name: string;
  role: string;
  category: NodeCategory;
  stage: PipelineStage;
  position: [number, number, number];
  color: string;
  accentColor: string;
  status: 'completed' | 'running' | 'pending' | 'failed';
  agent?: AgentNode;
};

const stageRanks: Record<PipelineStage, number> = {
  idle: 0,
  planning: 1,
  parallel_research: 2,
  critic_review: 3,
  final_synthesis: 4,
  completed: 5,
  cancelled: -1,
};

// Stage theme colors - luxury light workstation palette
const nodeThemes = {
  orchestrator: { color: '#1e293b', accent: '#475569' },
  specialist: { color: '#0284c7', accent: '#38bdf8' },      // Electric Sky/Blue
  critic: { color: '#7c3aed', accent: '#a78bfa' },
  synthesis: { color: '#059669', accent: '#34d399' },       // Mint/Emerald Synthesis
};

// Custom Multi-Layered Node Geometry for world-class technical aesthetic
function StylizedNodeMesh({
  node,
  selected,
  isActive,
  isPending,
  onSelect,
}: {
  node: GraphNode;
  selected: boolean;
  isActive: boolean;
  isPending: boolean;
  onSelect: () => void;
}) {
  const outerRingRef = useRef<THREE.Group>(null);
  const coreRef = useRef<THREE.Mesh>(null);
  const [hovered, setHovered] = useState(false);

  useFrame(({ clock }) => {
    const elapsed = clock.getElapsedTime();
    if (outerRingRef.current) {
      if (isActive) {
        outerRingRef.current.rotation.z = elapsed * 0.9;
        outerRingRef.current.rotation.y = elapsed * 0.45;
      } else {
        outerRingRef.current.rotation.z = elapsed * 0.15;
      }
    }
    if (coreRef.current) {
      const breath = isActive
        ? 1 + Math.sin(elapsed * 2.8 + node.position[0]) * 0.08
        : 1 + Math.sin(elapsed * 1.2) * 0.02;
      const hoverScale = hovered ? 1.18 : 1;
      coreRef.current.scale.setScalar(breath * hoverScale);
    }
  });

  const getGeometry = () => {
    switch (node.category) {
      case 'specialist':
        return <octahedronGeometry args={[0.26, 0]} />;
      case 'critic':
        return <cylinderGeometry args={[0.28, 0.28, 0.16, 6]} />;
      case 'synthesis':
        return <icosahedronGeometry args={[0.32, 1]} />;
      case 'orchestrator':
      default:
        return <sphereGeometry args={[0.26, 24, 24]} />;
    }
  };

  const coreOpacity = isPending ? 0.45 : 1;
  const ringOpacity = selected ? 0.9 : isActive ? 0.75 : isPending ? 0.2 : 0.4;

  return (
    <group position={node.position}>
      {/* Outer Gyroscopic Orbital Ring */}
      <group ref={outerRingRef}>
        <mesh>
          <ringGeometry args={[0.42, 0.45, 32]} />
          <meshBasicMaterial
            color={selected ? '#2563eb' : node.accentColor}
            side={THREE.DoubleSide}
            transparent
            opacity={ringOpacity}
          />
        </mesh>
        {selected && (
          <mesh>
            <ringGeometry args={[0.52, 0.54, 32]} />
            <meshBasicMaterial
              color="#3b82f6"
              side={THREE.DoubleSide}
              transparent
              opacity={0.4}
            />
          </mesh>
        )}
      </group>

      {/* Luminous Inner Glow Aura */}
      {(selected || isActive) && (
        <mesh>
          <sphereGeometry args={[0.56, 16, 16]} />
          <meshBasicMaterial
            color={node.color}
            transparent
            opacity={selected ? 0.2 : 0.1}
            depthWrite={false}
          />
        </mesh>
      )}

      {/* Core Node Mesh */}
      <mesh
        ref={coreRef}
        onClick={(e) => {
          e.stopPropagation();
          onSelect();
        }}
        onPointerOver={(e) => {
          e.stopPropagation();
          setHovered(true);
          document.body.style.cursor = 'pointer';
        }}
        onPointerOut={() => {
          setHovered(false);
          document.body.style.cursor = 'auto';
        }}
        castShadow
      >
        {getGeometry()}
        <meshStandardMaterial
          color={isPending ? '#94a3b8' : node.color}
          emissive={isPending ? '#64748b' : node.color}
          emissiveIntensity={selected ? 0.6 : isActive ? 0.4 : isPending ? 0.05 : 0.2}
          roughness={0.18}
          metalness={0.35}
          transparent
          opacity={coreOpacity}
        />
      </mesh>

      {/* High-Resolution HTML Micro-Label */}
      <Html
        center
        distanceFactor={9.5}
        style={{ pointerEvents: 'none', userSelect: 'none' }}
        position={[0, -0.62, 0]}
      >
        <div
          className={`flex flex-col items-center px-2.5 py-1 rounded-md text-[10px] font-medium transition-all duration-200 border whitespace-nowrap backdrop-blur-md ${
            selected
              ? 'bg-blue-600 text-white border-blue-500 shadow-md ring-2 ring-blue-300'
              : isActive
              ? 'bg-slate-900/90 text-white border-slate-700 shadow-sm'
              : isPending
              ? 'bg-white/80 text-slate-400 border-slate-200/60'
              : 'bg-white/95 text-slate-800 border-slate-200 shadow-xs'
          }`}
        >
          <span className="font-semibold tracking-tight">{node.name}</span>
          <span
            className={`text-[8.5px] font-mono uppercase tracking-wider ${
              selected ? 'text-blue-100' : isActive ? 'text-emerald-400' : isPending ? 'text-slate-400' : 'text-slate-500'
            }`}
          >
            {node.status}
          </span>
        </div>
      </Html>
    </group>
  );
}

// Flowing Curved Connection Arc between Stages
function FlowArc({
  from,
  to,
  color,
  active,
  highlighted,
  dimmed,
}: {
  from: [number, number, number];
  to: [number, number, number];
  color: string;
  active: boolean;
  highlighted: boolean;
  dimmed: boolean;
}) {
  const mid: [number, number, number] = [
    (from[0] + to[0]) / 2,
    (from[1] + to[1]) / 2 + 0.28,
    (from[2] + to[2]) / 2 - 0.15,
  ];

  const opacity = highlighted ? 0.95 : dimmed ? 0.08 : active ? 0.65 : 0.18;
  const lineWidth = highlighted ? 2.6 : active ? 1.8 : 1;

  return (
    <QuadraticBezierLine
      start={from}
      end={to}
      mid={mid}
      color={highlighted ? '#2563eb' : color}
      lineWidth={lineWidth}
      transparent
      opacity={opacity}
      dashed={!active && !highlighted}
      dashScale={4}
      dashSize={0.4}
      gapSize={0.25}
    />
  );
}

// Moving Data Packet / Particle along Active Links
function FlowPacket({
  from,
  to,
  color,
  speed = 0.22,
  offset = 0,
}: {
  from: [number, number, number];
  to: [number, number, number];
  color: string;
  speed?: number;
  offset?: number;
}) {
  const particleRef = useRef<THREE.Mesh>(null);

  useFrame(({ clock }) => {
    if (!particleRef.current) return;
    const t = (clock.getElapsedTime() * speed + offset) % 1;
    const mid = new THREE.Vector3(
      (from[0] + to[0]) / 2,
      (from[1] + to[1]) / 2 + 0.28,
      (from[2] + to[2]) / 2 - 0.15
    );
    const p1 = new THREE.Vector3(...from).lerp(mid, t);
    const p2 = mid.clone().lerp(new THREE.Vector3(...to), t);
    particleRef.current.position.copy(p1.lerp(p2, t));
  });

  return (
    <mesh ref={particleRef}>
      <sphereGeometry args={[0.045, 8, 8]} />
      <meshBasicMaterial color={color} toneMapped={false} />
    </mesh>
  );
}

// Camera controller that focuses on selected node smoothly
function CameraRig({ selectedPosition }: { selectedPosition: [number, number, number] | null }) {
  const { camera } = useThree();
  useFrame(() => {
    if (selectedPosition) {
      const targetLook = new THREE.Vector3(selectedPosition[0], selectedPosition[1], selectedPosition[2]);
      camera.lookAt(targetLook);
    }
  });
  return null;
}

function GraphScene({
  agents,
  currentStage,
  selectedAgentId,
  onSelectAgent,
}: GraphProps) {
  const stageLevel = stageRanks[currentStage] ?? 0;

  // Build Topology Nodes according to Multi-Agent Pipeline Architecture
  const nodes = useMemo<GraphNode[]>(() => {
    const specialists = agents.filter((a) => a.stage === 'parallel_research');
    const critics = agents.filter((a) => a.stage === 'critic_review');

    const result: GraphNode[] = [
      // Stage 0: DeepThread Core Orchestrator
      {
        id: 'CORE-ORCHESTRATOR',
        name: 'Research Orchestrator',
        role: 'LangGraph State Graph Controller',
        category: 'orchestrator',
        stage: 'planning',
        position: [-3.8, 0, 0],
        color: nodeThemes.orchestrator.color,
        accentColor: nodeThemes.orchestrator.accent,
        status: 'completed',
      },
    ];

    // Stage 1: Three Parallel Specialists (Spread vertically in column 1)
    const specPositions: [number, number, number][] = [
      [-2.1, 1.35, -0.1],
      [-2.1, 0, 0.15],
      [-2.1, -1.35, -0.1],
    ];
    specialists.forEach((agent, i) => {
      result.push({
        id: agent.id,
        name: agent.name.replace(/^Specialist \d+: /, ''),
        role: agent.role,
        category: 'specialist',
        stage: 'parallel_research',
        position: specPositions[i] || [-2.1, (i - 1) * 1.2, 0],
        color: nodeThemes.specialist.color,
        accentColor: nodeThemes.specialist.accent,
        status: agent.status,
        agent,
      });
    });

    const critic = critics[0];
    result.push({
      id: critic?.id || 'CRITIC-01',
      name: 'Research Critic',
      role: 'Reviews claims, evidence gaps, and uncertainty',
      category: 'critic',
      stage: 'critic_review',
      position: [0.2, 0, 0.05],
      color: nodeThemes.critic.color,
      accentColor: nodeThemes.critic.accent,
      status: critic?.status || (stageLevel >= 3 ? 'completed' : stageLevel === 2 ? 'running' : 'pending'),
      agent: critic,
    });

    // Final report synthesis by the central orchestrator
    result.push({
      id: 'SYNTHESIS-CORE',
      name: 'Final Synthesis',
      role: 'Calibrated Publication Synthesis',
      category: 'synthesis',
      stage: 'final_synthesis',
      position: [2.5, 0, 0],
      color: nodeThemes.synthesis.color,
      accentColor: nodeThemes.synthesis.accent,
      status: stageLevel >= 5 ? 'completed' : stageLevel === 4 ? 'running' : 'pending',
    });

    return result;
  }, [agents, stageLevel]);

  // Build Topology Directed Connections
  const nodeMap = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);

  const connections = useMemo(() => {
    const list: Array<{ fromId: string; toId: string; rank: number; color: string }> = [];

    const specialists = nodes.filter((n) => n.category === 'specialist');
    const critic = nodes.find((n) => n.category === 'critic');
    const synthesis = nodes.find((n) => n.category === 'synthesis');

    // Orchestrator -> Specialists
    specialists.forEach((spec) => {
      list.push({ fromId: 'CORE-ORCHESTRATOR', toId: spec.id, rank: 1, color: spec.color });
    });

    // All parallel specialists feed the critic; the critic informs final synthesis.
    if (critic) {
      specialists.forEach((spec) => list.push({ fromId: spec.id, toId: critic.id, rank: 2, color: critic.color }));
      if (synthesis) list.push({ fromId: critic.id, toId: synthesis.id, rank: 3, color: synthesis.color });
    }

    return list;
  }, [nodes]);

  const selectedNode = selectedAgentId ? nodeMap.get(selectedAgentId) : null;

  return (
    <>
      {/* Studio Lighting Setup for Luxury Light Palette */}
      <ambientLight intensity={1.8} color="#ffffff" />
      <directionalLight position={[4, 6, 5]} intensity={2.4} castShadow shadow-mapSize={1024} color="#f8fafc" />
      <directionalLight position={[-4, -2, -3]} intensity={0.9} color="#e0e7ff" />
      <pointLight position={[0, 2, 4]} intensity={5.5} color="#dbeafe" distance={12} />
      <pointLight position={[2, -1, 3]} intensity={4.0} color="#ede9fe" distance={10} />

      <CameraRig selectedPosition={selectedNode ? selectedNode.position : null} />

      <group position={[-0.3, 0, 0]}>
        {/* Draw Connection Arcs & Traveling Packets */}
        {connections.map((c, i) => {
          const from = nodeMap.get(c.fromId);
          const to = nodeMap.get(c.toId);
          if (!from || !to) return null;

          const isConnectedToSelected =
            selectedAgentId !== null && (c.fromId === selectedAgentId || c.toId === selectedAgentId);
          const isDimmed = selectedAgentId !== null && !isConnectedToSelected;
          const isActive = stageLevel >= c.rank;

          return (
            <React.Fragment key={`${c.fromId}-${c.toId}`}>
              <FlowArc
                from={from.position}
                to={to.position}
                color={c.color}
                active={isActive}
                highlighted={isConnectedToSelected}
                dimmed={isDimmed}
              />
              {isActive && (
                <FlowPacket
                  from={from.position}
                  to={to.position}
                  color={isConnectedToSelected ? '#3b82f6' : c.color}
                  speed={0.16}
                  offset={(i * 0.15) % 1}
                />
              )}
            </React.Fragment>
          );
        })}

        {/* Draw Topology Nodes */}
        {nodes.map((node) => {
          const isSelected = node.id === selectedAgentId;
          const nodeRank = stageRanks[node.stage] ?? 0;
          const isActive = stageLevel === nodeRank;
          const isPending = nodeRank > stageLevel && stageLevel !== 5;

          return (
            <StylizedNodeMesh
              key={node.id}
              node={node}
              selected={isSelected}
              isActive={isActive}
              isPending={isPending}
              onSelect={() => {
                if (node.agent) {
                  onSelectAgent(node.agent.id);
                }
              }}
            />
          );
        })}
      </group>

      <OrbitControls
        enablePan={true}
        enableZoom={true}
        minDistance={5}
        maxDistance={12}
        maxPolarAngle={Math.PI / 1.75}
        minPolarAngle={Math.PI / 3.8}
        target={[0.2, 0, 0]}
        dampingFactor={0.05}
      />
    </>
  );
}

// Resilient Fallback Boundary
class GraphErrorBoundary extends Component<{ children: React.ReactNode; fallback: React.ReactNode }, { hasError: boolean }> {
  state = { hasError: false };
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  render() {
    return this.state.hasError ? this.props.fallback : this.props.children;
  }
}

// High-Craft 2D Fallback for Low-Power Devices or Reduced Motion
export function ResearchGraph2DFallback({
  agents,
  selectedAgentId,
  onSelectAgent,
}: Pick<GraphProps, 'agents' | 'selectedAgentId' | 'onSelectAgent'>) {
  return (
    <div className="w-full p-8 bg-slate-50 border border-slate-200 rounded-xl">
      <div className="text-center mb-6">
        <h4 className="text-xs font-mono uppercase text-slate-500 font-bold tracking-wider">
          Multi-Agent Directed Graph (2D Fallback)
        </h4>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {agents.map((agent) => (
          <button
            key={agent.id}
            onClick={() => onSelectAgent(agent.id)}
            className={`p-3 rounded-lg border text-left transition-all ${
              selectedAgentId === agent.id
                ? 'bg-blue-50 border-blue-500 shadow-sm'
                : 'bg-white border-slate-200 hover:border-slate-300'
            }`}
          >
            <div className="text-[10px] font-mono text-slate-400">{agent.id}</div>
            <div className="text-xs font-semibold text-slate-900 mt-1">{agent.name}</div>
            <div className="text-[11px] text-slate-500 mt-0.5">{agent.role}</div>
            <span
              className={`inline-block mt-2 text-[10px] px-1.5 py-0.5 rounded font-mono uppercase ${
                agent.status === 'completed'
                  ? 'bg-emerald-50 text-emerald-700'
                  : agent.status === 'running'
                  ? 'bg-blue-50 text-blue-700'
                  : 'bg-slate-100 text-slate-600'
              }`}
            >
              {agent.status}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}

export default function ResearchGraph3D(props: GraphProps) {
  return (
    <GraphErrorBoundary fallback={<ResearchGraph2DFallback {...props} />}>
      <div className="research-graph-viewport">
        <Canvas
          camera={{ position: [0.2, 0.4, 7.8], fov: 44 }}
          dpr={[1, 2]}
          shadows
          gl={{
            antialias: true,
            alpha: true,
            powerPreference: 'high-performance',
          }}
        >
          <Suspense fallback={null}>
            <GraphScene {...props} />
          </Suspense>
        </Canvas>

        {/* HUD Overlay Indicators */}
        <div className="absolute top-3 right-3 flex items-center gap-2 pointer-events-none">
          <div className="px-2.5 py-1 rounded-md bg-white/90 backdrop-blur-md border border-slate-200/80 shadow-xs text-[10px] font-mono text-slate-600 flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
            <span>Interactive 3D Topology Active</span>
          </div>
        </div>

        <div className="absolute bottom-3 left-3 text-[11px] text-slate-500 bg-white/85 backdrop-blur-md border border-slate-200/80 px-3 py-1 rounded-md shadow-xs pointer-events-none">
          Drag to orbit &bull; Scroll to zoom &bull; Click node to inspect dossier
        </div>
      </div>
    </GraphErrorBoundary>
  );
}
