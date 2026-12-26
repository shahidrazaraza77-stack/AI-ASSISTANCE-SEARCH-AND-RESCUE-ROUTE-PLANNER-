import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { Crosshair, RotateCcw } from 'lucide-react'

function latLngToVector3(lat, lng, radius) {
  const phi = (90 - lat) * (Math.PI / 180)
  const theta = (lng + 180) * (Math.PI / 180)
  const x = -(radius * Math.sin(phi) * Math.cos(theta))
  const z = radius * Math.sin(phi) * Math.sin(theta)
  const y = radius * Math.cos(phi)
  return new THREE.Vector3(x, y, z)
}

const INDIA_ROT_Y = -((78.9 + 90) * Math.PI) / 180
const INDIA_ROT_X = (22.5 * Math.PI) / 180
const DEFAULT_ZOOM = 2.85

export default function OrbitGlobe3D({
  teams = [],
  victims = [],
  hazards = [],
  hazardEvents = [],
  missions = [],
}) {
  const mountRef = useRef(null)
  const [webglError, setWebglError] = useState(false)
  const [selectedMarker, setSelectedMarker] = useState(null)
  const controlsRef = useRef({
    focusIndia: () => {},
    resetView: () => {},
  })

  useEffect(() => {
    const container = mountRef.current
    if (!container) return undefined

    let renderer
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    } catch {
      setWebglError(true)
      return undefined
    }

    const width = container.clientWidth || 640
    const height = container.clientHeight || 440
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.setSize(width, height)
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.15
    container.innerHTML = ''
    container.appendChild(renderer.domElement)

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100)
    camera.position.set(0, 0.08, DEFAULT_ZOOM)

    // Natural sunlight & subtle space fill
    const ambient = new THREE.AmbientLight(0x1e3a5f, 0.55)
    scene.add(ambient)

    const sunLight = new THREE.DirectionalLight(0xfff7e6, 1.85)
    sunLight.position.set(4.5, 2.2, 4.2)
    scene.add(sunLight)

    const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.42)
    rimLight.position.set(-4.5, -1.5, -3.5)
    scene.add(rimLight)

    // Subtle deep-space starfield
    const starCount = 520
    const starPos = new Float32Array(starCount * 3)
    for (let i = 0; i < starCount; i++) {
      const r = 16 + Math.random() * 20
      const theta = Math.random() * Math.PI * 2
      const phi = Math.acos(2 * Math.random() - 1)
      starPos[i * 3] = r * Math.sin(phi) * Math.cos(theta)
      starPos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta)
      starPos[i * 3 + 2] = r * Math.cos(phi)
    }
    const starGeo = new THREE.BufferGeometry()
    starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3))
    const starMat = new THREE.PointsMaterial({
      color: 0xcbd5e1,
      size: 0.055,
      transparent: true,
      opacity: 0.65,
    })
    const stars = new THREE.Points(starGeo, starMat)
    scene.add(stars)

    // Earth group oriented to India & South Asia initially
    const earthGroup = new THREE.Group()
    earthGroup.rotation.y = INDIA_ROT_Y
    earthGroup.rotation.x = INDIA_ROT_X
    scene.add(earthGroup)

    const EARTH_R = 1.0
    const texLoader = new THREE.TextureLoader()
    const surfaceTex = texLoader.load('/textures/earth_atmos_2048.jpg')
    surfaceTex.colorSpace = THREE.SRGBColorSpace
    const normalTex = texLoader.load('/textures/earth_normal_2048.jpg')
    const specularTex = texLoader.load('/textures/earth_specular_2048.jpg')
    const cloudsTex = texLoader.load('/textures/earth_clouds_1024.png')

    const earthGeo = new THREE.SphereGeometry(EARTH_R, 64, 64)
    const earthMat = new THREE.MeshPhongMaterial({
      map: surfaceTex,
      normalMap: normalTex,
      normalScale: new THREE.Vector2(0.85, 0.85),
      specularMap: specularTex,
      specular: new THREE.Color(0x3b82f6),
      shininess: 22,
    })
    const earthMesh = new THREE.Mesh(earthGeo, earthMat)
    earthGroup.add(earthMesh)

    // Semi-transparent cloud layer
    const cloudGeo = new THREE.SphereGeometry(EARTH_R * 1.012, 64, 64)
    const cloudMat = new THREE.MeshPhongMaterial({
      map: cloudsTex,
      transparent: true,
      opacity: 0.72,
      depthWrite: false,
    })
    const cloudMesh = new THREE.Mesh(cloudGeo, cloudMat)
    earthGroup.add(cloudMesh)

    // Atmospheric Fresnel blue glow shader
    const atmoGeo = new THREE.SphereGeometry(EARTH_R * 1.11, 64, 64)
    const atmoMat = new THREE.ShaderMaterial({
      vertexShader: `
        varying vec3 vNormal;
        void main() {
          vNormal = normalize(normalMatrix * normal);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        varying vec3 vNormal;
        void main() {
          float intensity = pow(0.66 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 3.2);
          gl_FragColor = vec4(0.22, 0.68, 0.98, 1.0) * intensity * 0.95;
        }
      `,
      blending: THREE.AdditiveBlending,
      side: THREE.BackSide,
      transparent: true,
      depthWrite: false,
    })
    scene.add(new THREE.Mesh(atmoGeo, atmoMat))

    // Real SQLite & API geographic markers
    const markerGeo = new THREE.SphereGeometry(0.017, 14, 14)
    const interactiveMarkers = []
    const markerMaterials = []

    const addMarker = (lat, lng, colorHex, scale, meta) => {
      if (typeof lat !== 'number' || typeof lng !== 'number') return
      const mat = new THREE.MeshBasicMaterial({ color: colorHex })
      markerMaterials.push(mat)
      const mesh = new THREE.Mesh(markerGeo, mat)
      mesh.scale.setScalar(scale)
      mesh.position.copy(latLngToVector3(lat, lng, EARTH_R + 0.022))
      mesh.userData = meta
      earthGroup.add(mesh)
      interactiveMarkers.push(mesh)
    }

    teams.forEach((t) =>
      addMarker(t.latitude, t.longitude, 0x22c55e, 1.25, {
        kind: 'Rescue Team',
        label: t.name,
        detail: `${t.status} • ${t.latitude.toFixed(4)}, ${t.longitude.toFixed(4)}`,
      }),
    )
    victims.forEach((v) =>
      addMarker(
        v.latitude,
        v.longitude,
        v.priority === 'Critical' ? 0xef4444 : 0xf59e0b,
        1.1,
        {
          kind: `Victim (${v.priority})`,
          label: v.identifier,
          detail: `${v.status} • ${v.latitude.toFixed(4)}, ${v.longitude.toFixed(4)}`,
        },
      ),
    )
    hazards.forEach((h) =>
      addMarker(h.latitude, h.longitude, 0xf97316, 1.05, {
        kind: `Hazard Zone (${h.severity})`,
        label: h.hazard_type,
        detail: `${h.latitude.toFixed(4)}, ${h.longitude.toFixed(4)} • ${h.radius}m`,
      }),
    )
    hazardEvents.forEach((ev) =>
      addMarker(ev.latitude, ev.longitude, 0xef4444, 1.15, {
        kind: `Hazard Event (${ev.status})`,
        label: ev.hazard_type,
        detail: `${ev.source_name} • ${ev.latitude.toFixed(4)}, ${ev.longitude.toFixed(4)}`,
      }),
    )
    missions.forEach((m) =>
      addMarker(m.destination_latitude, m.destination_longitude, 0x38bdf8, 1.0, {
        kind: `Mission (${m.status})`,
        label: m.name,
        detail: `${m.destination_latitude.toFixed(4)}, ${m.destination_longitude.toFixed(4)}`,
      }),
    )

    // Subtle secondary orbital paths
    const orbit1Geo = new THREE.TorusGeometry(1.36, 0.0025, 8, 96)
    const orbit1Mat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.22,
    })
    const orbit1 = new THREE.Mesh(orbit1Geo, orbit1Mat)
    orbit1.rotation.x = Math.PI / 2.5
    orbit1.rotation.y = 0.35
    scene.add(orbit1)

    const orbit2Geo = new THREE.TorusGeometry(1.48, 0.002, 8, 96)
    const orbit2Mat = new THREE.MeshBasicMaterial({
      color: 0x818cf8,
      transparent: true,
      opacity: 0.16,
    })
    const orbit2 = new THREE.Mesh(orbit2Geo, orbit2Mat)
    orbit2.rotation.x = Math.PI / 3.1
    orbit2.rotation.y = -0.55
    scene.add(orbit2)

    const satGeo = new THREE.OctahedronGeometry(0.024, 0)
    const sat1Mat = new THREE.MeshBasicMaterial({ color: 0x22d3ee })
    const sat2Mat = new THREE.MeshBasicMaterial({ color: 0x818cf8 })
    const sat1 = new THREE.Mesh(satGeo, sat1Mat)
    const sat2 = new THREE.Mesh(satGeo, sat2Mat)
    orbit1.add(sat1)
    orbit2.add(sat2)

    // Camera & rotation state with smooth transitions
    let isDragging = false
    let dragDist = 0
    let prevX = 0
    let prevY = 0
    let targetZoom = DEFAULT_ZOOM
    let targetRotX = null
    let targetRotY = null

    controlsRef.current.focusIndia = () => {
      targetRotY = INDIA_ROT_Y
      targetRotX = INDIA_ROT_X
      targetZoom = 2.35
    }
    controlsRef.current.resetView = () => {
      targetRotY = INDIA_ROT_Y
      targetRotX = INDIA_ROT_X
      targetZoom = DEFAULT_ZOOM
      setSelectedMarker(null)
    }

    const raycaster = new THREE.Raycaster()
    const pointer = new THREE.Vector2()

    const onPointerDown = (e) => {
      isDragging = true
      dragDist = 0
      prevX = e.clientX
      prevY = e.clientY
      targetRotX = null
      targetRotY = null
    }
    const onPointerMove = (e) => {
      if (!isDragging) return
      const dx = e.clientX - prevX
      const dy = e.clientY - prevY
      dragDist += Math.hypot(dx, dy)
      prevX = e.clientX
      prevY = e.clientY
      earthGroup.rotation.y += dx * 0.005
      earthGroup.rotation.x = Math.max(-1.1, Math.min(1.1, earthGroup.rotation.x + dy * 0.005))
    }
    const onPointerUp = (e) => {
      if (isDragging && dragDist < 5) {
        const rect = renderer.domElement.getBoundingClientRect()
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1
        raycaster.setFromCamera(pointer, camera)
        const hits = raycaster.intersectObjects(interactiveMarkers, false)
        if (hits.length > 0) {
          setSelectedMarker(hits[0].object.userData)
        }
      }
      isDragging = false
    }
    const onWheel = (e) => {
      e.preventDefault()
      targetZoom = Math.max(1.85, Math.min(4.6, targetZoom + e.deltaY * 0.0022))
    }

    const dom = renderer.domElement
    dom.addEventListener('pointerdown', onPointerDown)
    window.addEventListener('pointermove', onPointerMove)
    window.addEventListener('pointerup', onPointerUp)
    dom.addEventListener('wheel', onWheel, { passive: false })

    const resizeObserver = new ResizeObserver(() => {
      if (!container) return
      const w = container.clientWidth || 640
      const h = container.clientHeight || 440
      camera.aspect = w / h
      camera.updateProjectionMatrix()
      renderer.setSize(w, h)
    })
    resizeObserver.observe(container)

    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

    let animId = 0
    let t = 0
    const animate = () => {
      animId = requestAnimationFrame(animate)
      camera.position.z += (targetZoom - camera.position.z) * 0.08

      if (targetRotX !== null && targetRotY !== null) {
        earthGroup.rotation.x += (targetRotX - earthGroup.rotation.x) * 0.08
        earthGroup.rotation.y += (targetRotY - earthGroup.rotation.y) * 0.08
        if (
          Math.abs(targetRotX - earthGroup.rotation.x) < 0.002 &&
          Math.abs(targetRotY - earthGroup.rotation.y) < 0.002
        ) {
          targetRotX = null
          targetRotY = null
        }
      } else if (!prefersReduced && !isDragging) {
        earthGroup.rotation.y += 0.0008
      }

      if (!prefersReduced) {
        t += 0.01
        cloudMesh.rotation.y += 0.00035
        sat1.position.set(Math.cos(t) * 1.36, Math.sin(t) * 1.36, 0)
        sat2.position.set(Math.cos(-t * 0.75) * 1.48, Math.sin(-t * 0.75) * 1.48, 0)
        stars.rotation.y += 0.00012
      } else {
        sat1.position.set(1.36, 0, 0)
        sat2.position.set(-1.48, 0, 0)
      }

      renderer.render(scene, camera)
    }
    animate()

    return () => {
      cancelAnimationFrame(animId)
      resizeObserver.disconnect()
      dom.removeEventListener('pointerdown', onPointerDown)
      window.removeEventListener('pointermove', onPointerMove)
      window.removeEventListener('pointerup', onPointerUp)
      dom.removeEventListener('wheel', onWheel)
      surfaceTex.dispose()
      normalTex.dispose()
      specularTex.dispose()
      cloudsTex.dispose()
      earthGeo.dispose()
      earthMat.dispose()
      cloudGeo.dispose()
      cloudMat.dispose()
      atmoGeo.dispose()
      atmoMat.dispose()
      markerGeo.dispose()
      markerMaterials.forEach((m) => m.dispose())
      orbit1Geo.dispose()
      orbit1Mat.dispose()
      orbit2Geo.dispose()
      orbit2Mat.dispose()
      satGeo.dispose()
      sat1Mat.dispose()
      sat2Mat.dispose()
      starGeo.dispose()
      starMat.dispose()
      renderer.dispose()
    }
  }, [teams, victims, hazards, hazardEvents, missions])

  if (webglError) {
    return (
      <div className="tactical-empty" style={{ height: '100%', justifyContent: 'center' }}>
        <span>3D WebGL context unavailable on this device.</span>
        <span style={{ fontSize: '0.72rem' }}>
          India Sector Reference: 22.50° N, 78.90° E • {teams.length} Teams • {victims.length} Victims
        </span>
      </div>
    )
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: '100%', minHeight: '420px' }}>
      <div
        ref={mountRef}
        style={{ width: '100%', height: '100%', minHeight: '420px', cursor: 'grab' }}
        aria-label="Interactive Realistic 3D Earth Globe"
      />

      <div
        style={{
          position: 'absolute',
          top: '3.1rem',
          right: '1rem',
          display: 'flex',
          gap: '0.45rem',
          zIndex: 4,
        }}
      >
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => controlsRef.current.focusIndia()}
          title="Focus on India"
        >
          <Crosshair size={13} />
          Focus India
        </button>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => controlsRef.current.resetView()}
          title="Reset default Earth view"
        >
          <RotateCcw size={13} />
          Reset
        </button>
      </div>

      {selectedMarker && (
        <div
          className="orbit-hud-pill"
          style={{
            position: 'absolute',
            bottom: '3.1rem',
            left: '1rem',
            zIndex: 4,
            borderRadius: '8px',
            padding: '0.5rem 0.75rem',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start',
            gap: '0.15rem',
          }}
        >
          <strong style={{ color: 'var(--accent-cyan)', fontSize: '0.74rem' }}>
            {selectedMarker.kind}: {selectedMarker.label}
          </strong>
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.68rem' }}>
            {selectedMarker.detail}
          </span>
        </div>
      )}
    </div>
  )
}
