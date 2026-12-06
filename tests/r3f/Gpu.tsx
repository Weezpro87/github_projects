import * as THREE from 'three/webgpu';
import { Canvas, extend, useFrame, type ThreeToJSXElements } from '@react-three/fiber';
import { color, mix, uv, time, sin } from 'three/tsl';
import { useMemo } from 'react';
import { createRoot } from 'react-dom/client';
declare module '@react-three/fiber' { interface ThreeElements extends ThreeToJSXElements<typeof THREE> {} }
extend(THREE as any);
function Glow() {
  const material = useMemo(() => { const m = new THREE.MeshStandardNodeMaterial();
    m.colorNode = mix(color('#ff3366'), color('#33ccff'), sin(time.add(uv().y.mul(6))).mul(0.5).add(0.5)); return m; }, []);
  let n = 0; useFrame(() => { if (++n === 10) (window as any).__done = 'ok'; });
  return (<mesh material={material}><torusKnotGeometry args={[1, 0.3, 200, 32]} /></mesh>);
}
function App() {
  return (
    <Canvas style={{ width: 400, height: 300 }} shadows={{ enabled: false, type: THREE.PCFShadowMap }} gl={async (props) => { const renderer = new THREE.WebGPURenderer({ ...(props as any), forceWebGL: true }); await renderer.init(); return renderer; }}>
      <directionalLight position={[3, 3, 3]} intensity={3} />
      <Glow />
    </Canvas>
  );
}
createRoot(document.getElementById('root')!).render(<App />);
