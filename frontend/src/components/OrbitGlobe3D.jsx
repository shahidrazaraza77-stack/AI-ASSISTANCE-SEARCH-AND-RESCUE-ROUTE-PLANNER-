import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { Crosshair, RotateCcw, ZoomIn, ZoomOut } from 'lucide-react'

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
const DEFAULT_ZOOM = 2.99
const HERO_INITIAL_ZOOM = 2.99

export default function OrbitGlobe3D({
  teams = [],
  victims = [],
  hazards = [],
  hazardEvents = [],
  missions = [],
  variant = 'dashboard',
}) {
  const isHero = variant === 'hero'
  const minH = isHero ? '540px' : '420px'
  const mountRef = useRef(null)
  const [webglError, setWebglError] = useState(false)
  const [selectedMarker, setSelectedMarker] = useState(null)
  const controlsRef = useRef({
    focusIndia: () => {},
    resetView: () => {},
    zoomIn: () => {},
    zoomOut: () => {},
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

    const initialZoom = isHero ? HERO_INITIAL_ZOOM : DEFAULT_ZOOM
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100)
    camera.position.set(0, 0.08, initialZoom)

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
    const lightsTex = texLoader.load('/textures/earth_lights_2048.png')
    lightsTex.colorSpace = THREE.SRGBColorSpace

    const earthGeo = new THREE.SphereGeometry(EARTH_R, 64, 64)
    const earthMat = new THREE.MeshPhongMaterial({
      map: surfaceTex,
      normalMap: normalTex,
      normalScale: new THREE.Vector2(0.85, 0.85),
      specularMap: specularTex,
      specular: new THREE.Color(0x38bdf8),
      shininess: 24,
      emissiveMap: lightsTex,
      emissive: new THREE.Color(0xffb347),
      emissiveIntensity: 1.55,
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
          float intensity = pow(0.69 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 2.8);
          gl_FragColor = vec4(0.18, 0.76, 1.0, 1.0) * intensity * 1.32;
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

    // Glowing multi-orbit rings (cyan + orange) with revolving energy pulse + 3D satellites
    const orbitDisposables = []
    const orbitShaders = []
    const createOrbitRing = (radius, tube, colorHex, opacity, rotX, rotY, speed, phase) => {
      const geo = new THREE.TorusGeometry(radius, tube, 10, 144)
      const mat = new THREE.ShaderMaterial({
        uniforms: {
          uColor: { value: new THREE.Color(colorHex) },
          uTime: { value: 0 },
          uSpeed: { value: speed },
          uPhase: { value: phase },
          uBaseOpacity: { value: opacity * 0.5 },
        },
        vertexShader: `
          varying vec3 vPos;
          void main() {
            vPos = position;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          uniform vec3 uColor;
          uniform float uTime;
          uniform float uSpeed;
          uniform float uPhase;
          uniform float uBaseOpacity;
          varying vec3 vPos;
          void main() {
            float angle = atan(vPos.y, vPos.x);
            float head = uTime * uSpeed + uPhase;
            float pulse = pow(max(0.0, cos(angle - head)), 7.0);
            float alpha = clamp(uBaseOpacity + pulse * 0.85, 0.0, 1.0);
            vec3 col = mix(uColor, vec3(1.0), pulse * 0.55);
            gl_FragColor = vec4(col, alpha);
          }
        `,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
      orbitShaders.push(mat)
      const ring = new THREE.Mesh(geo, mat)
      ring.rotation.x = rotX
      ring.rotation.y = rotY
      scene.add(ring)
      orbitDisposables.push(geo, mat)
      return ring
    }

    const orbit1 = createOrbitRing(1.34, 0.005, 0x22d3ee, 0.85, Math.PI / 2.45, 0.32, 1.0, 0.0)
    const orbit2 = createOrbitRing(1.46, 0.0045, 0xff7b1c, 0.82, Math.PI / 3.05, -0.52, -0.78, 0.0)
    const orbit3 = createOrbitRing(1.56, 0.0035, 0x38bdf8, 0.65, Math.PI / 2.1, -0.22, 0.62, 2.1)
    const orbit4 = createOrbitRing(1.26, 0.003, 0xff9f43, 0.62, Math.PI / 3.6, 0.62, -0.92, 1.2)

    const satBodyGeo = new THREE.BoxGeometry(0.036, 0.024, 0.024)
    const satWingGeo = new THREE.BoxGeometry(0.095, 0.004, 0.032)
    const satBodyMat = new THREE.MeshBasicMaterial({ color: 0xfbbf24 })
    const satWingMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8 })
    orbitDisposables.push(satBodyGeo, satWingGeo, satBodyMat, satWingMat)

    const createSatellite = (parentRing) => {
      const grp = new THREE.Group()
      grp.add(new THREE.Mesh(satBodyGeo, satBodyMat))
      const leftWing = new THREE.Mesh(satWingGeo, satWingMat)
      leftWing.position.x = -0.068
      const rightWing = new THREE.Mesh(satWingGeo, satWingMat)
      rightWing.position.x = 0.068
      grp.add(leftWing, rightWing)
      parentRing.add(grp)
      return grp
    }

    const sat1 = createSatellite(orbit1)
    const sat2 = createSatellite(orbit2)
    const sat3 = createSatellite(orbit3)
    const sat4 = createSatellite(orbit4)

    // Camera & rotation state with smooth transitions
    let isDragging = false
    let dragDist = 0
    let prevX = 0
    let prevY = 0
    let targetZoom = initialZoom
    let targetRotX = null
    let targetRotY = null

    controlsRef.current.focusIndia = () => {
      targetRotY = INDIA_ROT_Y
      targetRotX = INDIA_ROT_X
      targetZoom = 2.25
    }
    controlsRef.current.resetView = () => {
      targetRotY = INDIA_ROT_Y
      targetRotX = INDIA_ROT_X
      targetZoom = initialZoom
      setSelectedMarker(null)
    }
    controlsRef.current.zoomIn = () => {
      targetZoom = Math.max(1.75, targetZoom - 0.25)
    }
    controlsRef.current.zoomOut = () => {
      targetZoom = Math.min(4.6, targetZoom + 0.25)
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
    if (!isHero) {
      dom.addEventListener('wheel', onWheel, { passive: false })
    }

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
        orbitShaders.forEach((sh) => {
          sh.uniforms.uTime.value = t
        })
        cloudMesh.rotation.y += 0.00035
        sat1.position.set(Math.cos(t) * 1.34, Math.sin(t) * 1.34, 0)
        sat1.lookAt(0, 0, 0)
        sat2.position.set(Math.cos(-t * 0.78) * 1.46, Math.sin(-t * 0.78) * 1.46, 0)
        sat2.lookAt(0, 0, 0)
        if (sat3) {
          sat3.position.set(Math.cos(t * 0.62 + 2.1) * 1.56, Math.sin(t * 0.62 + 2.1) * 1.56, 0)
          sat3.lookAt(0, 0, 0)
        }
        if (sat4) {
          sat4.position.set(Math.cos(-t * 0.92 + 1.2) * 1.26, Math.sin(-t * 0.92 + 1.2) * 1.26, 0)
          sat4.lookAt(0, 0, 0)
        }
        stars.rotation.y += 0.00012
      } else {
        sat1.position.set(1.34, 0, 0)
        sat2.position.set(-1.46, 0, 0)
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
      if (!isHero) {
        dom.removeEventListener('wheel', onWheel)
      }
      surfaceTex.dispose()
      normalTex.dispose()
      specularTex.dispose()
      cloudsTex.dispose()
      lightsTex.dispose()
      earthGeo.dispose()
      earthMat.dispose()
      cloudGeo.dispose()
      cloudMat.dispose()
      atmoGeo.dispose()
      atmoMat.dispose()
      markerGeo.dispose()
      markerMaterials.forEach((m) => m.dispose())
      orbitDisposables.forEach((d) => d.dispose())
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
    <div style={{ position: 'relative', width: '100%', height: '100%', minHeight: minH }}>
      <div
        ref={mountRef}
        style={{ width: '100%', height: '100%', minHeight: minH, cursor: 'grab' }}
        aria-label="Interactive Realistic 3D Earth Globe"
      />

      <div
        style={{
          position: 'absolute',
          top: isHero ? '0.9rem' : '3.1rem',
          right: '1rem',
          display: 'flex',
          gap: '0.45rem',
          zIndex: 4,
        }}
      >
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => controlsRef.current.zoomIn()}
          title="Zoom in Earth"
          aria-label="Zoom in Earth"
        >
          <ZoomIn size={13} />
        </button>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => controlsRef.current.zoomOut()}
          title="Zoom out Earth"
          aria-label="Zoom out Earth"
        >
          <ZoomOut size={13} />
        </button>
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
