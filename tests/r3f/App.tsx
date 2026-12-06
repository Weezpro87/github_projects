import { Canvas, useFrame, useThree, extend, type ThreeElement } from '@react-three/fiber';
import { OrbitControls, Environment, ContactShadows, useGLTF, useAnimations, Clone } from '@react-three/drei';
import { useRef, Suspense, useEffect } from 'react';
import * as THREE from 'three';
import { createRoot } from 'react-dom/client';

class MyMaterial extends THREE.MeshStandardMaterial {}
extend({ MyMaterial });
declare module '@react-three/fiber' { interface ThreeElements { myMaterial: ThreeElement<typeof MyMaterial> } }

function Spinner() {
  const ref = useRef<THREE.Mesh>(null!);
  const gl = useThree((s) => s.gl);
  useFrame((state, delta) => { ref.current.rotation.y += delta; void state.clock.elapsedTime; void gl; });
  return (<mesh ref={ref} castShadow><boxGeometry args={[1, 1, 1]} /><myMaterial color="#ff5533" roughness={0.4} /></mesh>);
}
function Model({ url }: { url: string }) {
  const { scene, animations } = useGLTF(url);
  const { actions } = useAnimations(animations, scene);
  useEffect(() => { actions[Object.keys(actions)[0]]?.play(); }, [actions]);
  useEffect(() => { (window as any).__done = 'ok'; }, []);
  return <><primitive object={scene} /><Clone object={scene} position={[2, 0, 0]} /></>;
}
useGLTF.preload('/fixtures/model.glb');
function App() {
  return (
    <Canvas shadows="percentage" dpr={[1, 2]} camera={{ position: [3, 2, 5], fov: 50 }} style={{ width: 400, height: 300 }}>
      <Suspense fallback={null}>
        <Environment files="/fixtures/env.hdr" backgroundBlurriness={0.3} environmentIntensity={1} />
        <Model url="/fixtures/model.glb" />
      </Suspense>
      <directionalLight position={[5, 10, 5]} intensity={3} castShadow shadow-radius={4} />
      <Spinner />
      <ContactShadows position={[0, -0.5, 0]} opacity={0.5} blur={2} />
      <OrbitControls makeDefault enableDamping />
    </Canvas>
  );
}
createRoot(document.getElementById('root')!).render(<App />);
