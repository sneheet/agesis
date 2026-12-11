# NEXORA God's Eye / 3D Spatial Intelligence — Handoff Package

Welcome to the **NEXORA God’s Eye (`/geo`)** complete feature transfer package.

This folder (`TRANSFER`) is a **completely self-contained handoff** containing all source code, services, shader pipelines, TypeScript types, configuration snippets, styles, and integration instructions required to run God's Eye in your application.

---

## 1. What Is NEXORA God's Eye?

**God's Eye** is NEXORA’s geospatial command and reconnaissance subsystem, featuring:

* **3D Cesium Geospatial Globe**: Real-time 3D planetary rendering with Esri World Satellite Imagery, OpenStreetMap, and optional Cesium Ion 3D photogrammetry / Google 3D Tiles.
* **Live ADS-B Flight Tracking**: Real-time global flight radar with automatic fallback across **Aviationstack**, **AirLabs**, **OpenSky Network**, and procedural synthetic flight corridors.
* **Universal Tactical Search Bar**:
  * ✈ **Flight Numbers / Callsigns** (`AI101`, `6E419`, `EK501`, `AIC682`): Directly locates and centers the matching aircraft at 2,500m tactical distance.
  * 📍 **Geographic Locations** (`Yelahanka`, `Bengaluru`, `Mumbai`, `Delhi`, `Kempegowda International Airport`): Resolves coordinates and navigates the camera to a 15km overview.
  * ◎ **Direct Coordinates** (`13.1007, 77.5963`): Direct camera flight to exact latitude/longitude.
* **Dynamic Sector HUD**: Real-time tactical overlay that dynamically identifies metropolitan and regional maritime sectors (`BENGALURU METRO SECTOR`, `MUMBAI METRO SECTOR`, `ARABIAN SEA SECTOR`, etc.) with `• TACTICAL ORBIT ACTIVE`.
* **Screen-Space Detection Overlay**: 2D Canvas overlay that renders military-style bounding boxes with real-time screen projection around tracked aircraft and subjects.
* **Multi-Sensor GLSL Shader Stages**: Switchable real-time post-processing shaders:
  * Optical Satellite (Normal)
  * NVG Gen-3 Night Vision (530nm phosphor green)
  * FLIR Thermal Infrared (Ironbow thermal spectrum)
  * CRT Analytical Terminal (Phosphor scanlines & curvature)
  * High-Contrast Recon (Noir)
  * Arctic Reconnaissance (Snow)
* **Investigative Network Integration**: 3D polylines linking co-located subjects, burner phones, vehicles, and freight terminals with interactive relationship picking.
* **Zero-Setup Keyless Mode**: Operates out of the box with zero required API keys or credit cards.

---

## 2. Main Entry Components

| Component | Path | Use Case |
| :--- | :--- | :--- |
| **`GeoAnalysisView`** | `src/components/geo/GeoAnalysisView.tsx` | Recommended. Complete view featuring both the **3D Cesium Globe** and the **2D Tactical Grid** fallback. |
| **`SpatialIntelligenceView`** | `src/components/spatial/SpatialIntelligenceView.tsx` | Direct 3D Cesium Viewport (Command bar, Shaders, HUD, Universal Search, and Globe). |

---

## 3. Package Structure

```
TRANSFER/
├── README.md                          <- This document
├── GODS-EYE-FILE-MANIFEST.md          <- Complete inventory of all 32 files
├── .env.example                       <- Environment variable template (no secrets)
├── package-requirements.json          <- NPM package dependencies & versions
├── src/                               <- Complete source code
│   ├── components/
│   │   ├── geo/GeoAnalysisView.tsx    <- Entry container (3D/2D switcher)
│   │   ├── spatial/                   <- Cesium engine, HUD, Overlay, Shaders, Search
│   │   ├── motion/                    <- Framer Motion page transitions
│   │   └── common/Badge.tsx           <- Tactical status & entity chips
│   ├── services/                      <- Flight provider, spatial adapter, geocoding
│   ├── types/                         <- Spatial & investigation TypeScript definitions
│   └── data/syntheticData.ts          <- Initial investigation sector seed data
├── config/
│   ├── vite.config.snippet.ts         <- Vite plugin & proxy configuration
│   └── cesium.config.md               <- Cesium WebGL asset bundling guide
├── styles/
│   └── gods-eye.css                   <- Tactical styles & Cesium credit repositioning
└── integration/
    ├── INTEGRATION-GUIDE.md           <- Step-by-step setup guide
    └── VITE-PROXY-REQUIREMENTS.md     <- Reverse proxy merging guide
```

---

## 4. Quickstart (Under 5 Minutes)

### Step 1: Copy Source Files
Copy the `src/` directory from `TRANSFER/` into your project:
```bash
cp -r TRANSFER/src/* my-project/src/
```

### Step 2: Install NPM Dependencies
```bash
npm install cesium@^1.145.0 vite-plugin-cesium@^1.2.23 lucide-react@^1.46.0 framer-motion@^13.4.0 clsx@^2.1.1 tailwind-merge@^3.7.0
```

### Step 3: Update `vite.config.ts`
Import `vite-plugin-cesium` and add the 4 reverse proxies. See `config/vite.config.snippet.ts` for the complete snippet:
```typescript
import cesiumPlugin from 'vite-plugin-cesium';

export default defineConfig({
  plugins: [react(), tailwindcss(), cesiumPlugin()],
  server: {
    proxy: {
      '/api/opensky': { target: 'https://opensky-network.org/api', changeOrigin: true, rewrite: p => p.replace(/^\/api\/opensky/, '') },
      '/api/aviationstack': { target: 'https://api.aviationstack.com/v1', changeOrigin: true, rewrite: p => p.replace(/^\/api\/aviationstack/, '') },
      '/api/airlabs': { target: 'https://airlabs.co/api/v9', changeOrigin: true, rewrite: p => p.replace(/^\/api\/airlabs/, '') },
      '/api/nominatim': { target: 'https://nominatim.openstreetmap.org', changeOrigin: true, rewrite: p => p.replace(/^\/api\/nominatim/, ''), headers: { 'User-Agent': 'NexoraIntelligence/1.0' } }
    }
  }
});
```

### Step 4: Import Styles
Import the included stylesheet in your `src/index.css` or `src/main.tsx`:
```css
@import "./styles/gods-eye.css";
```

### Step 5: Mount Route `/geo`
In your router or navigation switcher:
```tsx
import { GeoAnalysisView } from './components/geo/GeoAnalysisView';
import { INITIAL_GEO_POINTS } from './data/syntheticData';

// Mount on route '/geo':
<GeoAnalysisView geoPoints={INITIAL_GEO_POINTS} />
```

### Step 6: Run Dev Server
```bash
npm run dev
```
Open `http://localhost:5173/geo` to explore God's Eye!

---

## 5. Verification Checklist

1. **Globe Rendering**: Cesium renders smooth 3D globe with starry space background and Esri satellite imagery.
2. **Flight Search**: Type `AI101` in the search bar $\to$ Camera centers smoothly on the aircraft at 2,500m tactical distance.
3. **Location Search**: Type `Yelahanka` $\to$ Camera glides to Bengaluru North ($13.1007^\circ\text{N}, 77.5963^\circ\text{E}$), and the HUD displays `BENGALURU METRO SECTOR • TACTICAL ORBIT ACTIVE`.
4. **Coordinate Search**: Type `13.1007, 77.5963` $\to$ Navigates directly to coordinates.
5. **Sensor Shaders**: Toggle `NVG`, `FLIR`, `CRT`, `Noir`, `Snow` to verify WebGL post-processing shaders.
6. **Camera Freedom**: Rotate, pitch, zoom, and pan freely after camera movements complete.

---

## 6. Detailed Documentation Links

* [**INTEGRATION-GUIDE.md**](./integration/INTEGRATION-GUIDE.md): Full step-by-step developer integration manual.
* [**VITE-PROXY-REQUIREMENTS.md**](./integration/VITE-PROXY-REQUIREMENTS.md): Technical proxy and CORS guide.
* [**GODS-EYE-FILE-MANIFEST.md**](./GODS-EYE-FILE-MANIFEST.md): Inventory and purpose of all 32 files.
* [**cesium.config.md**](./config/cesium.config.md): Cesium WebGL asset bundling and lifecycle rules.
