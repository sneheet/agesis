# AEGIS Portable UI/UX Package

A fully isolated, modular, and portable extraction of the **AEGIS (AI-Assisted Investigative Intelligence Platform)** user interface.

This package contains **only** the reusable UI/UX layer. It has zero dependencies on Python, FastAPI, database engines, or backend AI/LLM services. It uses an adapter architecture that separates presentation logic from data fetching, making it ready to drop into any external project or connect to any REST, GraphQL, or WebSocket API.

---

## 1. What Is Included

Everything required to faithfully reproduce the project's original UI/UX has been extracted and organized:

- **All HTML & Page Shells**: Case Picker Gate modal (`#gate`), Global Header (`#top`), Expandable Navigation Rail (`#rail`), Main Workspace (`#work`), Active Case Banner (`#casebar`), Slide-out Inspection Drawer (`#drawer`), and Floating Toast (`#toast`).
- **All 7 Investigative Screens / Layers**:
  1. `Overview`: High-level metrics, ranked intermediary lead card, workflow methodology strip, quick action triggers.
  2. `Network Graph`: Full-screen interactive SVG entity topology, drag-to-pan, wheel-zoom, and entity inspector panel with relationship types and connection jumps.
  3. `Timeline`: Chronological event feed with category glyphs, critical incident highlighting, entity tags, and ascending/descending sorting.
  4. `Geospatial Map`: 2D projected SVG coordinate canvas with graticule grid, transit corridors, role-based pin markers, location detail inspector, and 3D globe toggle integration.
  5. `Evidence Vault`: Dense, searchable, sortable record table with column sorting and verified cryptographic integrity badges.
  6. `Flash Mode (AI Investigator)`: Split-screen interface with query input, suggestion pills, simulated pipeline execution stages, evidence-backed finding cards, confidence gauges, and live right-column context tabs (Graph / Timeline / Money).
  7. `Deep Analysis`: Multi-stage deterministic analysis runner with animated progress indicators, live timer, and synthesized intelligence report with cross-case context and raw report modal.
- **All Reusable Components & Modals**:
  - Semantic integrity pills (`.pill.ok`, `.pill.alert`, `.pill.warn`, `.pill.info`)
  - Shimmering skeleton loaders (`.sk`)
  - Metric stat rows & cards (`.stats`, `.stat`)
  - Evidence chips with click handlers (`.chip`, `.chip.link`)
  - Buttons (`.btn`, `.btn.primary`, `.btn.big`)
  - Dense data tables (`.tbl`, `.tblwrap`)
  - Raw record slide-out drawer (`#drawer`, `#drawer.open`) with metadata key-value rows, document mentions, and JSON viewer
  - Dropdown case selector menu (`#caseMenu`)
  - Floating toast notification system (`#toast`)
- **All Styles & Design Tokens**:
  - `styles/theme.css`: Theme variables, typography, custom scrollbars, accessibility resets (`prefers-reduced-motion`).
  - `styles/layout.css`: Shell layouts, header, rail, workspace, banner, responsive rules.
  - `styles/components.css`: Buttons, pills, chips, tables, drawer, toast, methodology strip.
  - `styles/views.css`: Flash mode split layout, pipeline stages, findings, deep analysis report.
  - `styles/visualizations.css`: Network graph canvas and geospatial map canvas.
- **All SVG Icons**: 100% vector SVG icons embedded for all navigation buttons, shield logos, status checks, chevrons, close buttons, and pipeline markers.
- **Data Adapter Layer**: Abstract interface contract (`data-adapter/adapter-interface.js`) and default provider (`data-adapter/default-adapter.js`).

---

## 2. What Was Intentionally Excluded

To keep this package purely focused on the UI/UX presentation:

- ❌ **FastAPI Backend & Python Code**: No `app.py`, `engine.py`, `router.py`, `data.py`, or `eval.py`.
- ❌ **Databases & Local Datasets**: No direct database drivers, SQL connections, or raw corpus files.
- ❌ **Server-Side AI/LLM Logic**: No OpenAI, Anthropic, or external inference calls.
- ❌ **Business/Investigative Algorithms**: Graph betweenness scoring, money flow consolidation math, and SHA-256 ledger chaining are handled either by your future backend or simulated via the adapter.
- ❌ **Authentication & Server Session State**: No cookies, session tokens, or login middleware.

---

## 3. Directory Layout

```
ui-ux/
├── index.html                       # HTML application shell & gate
├── styles/
│   ├── theme.css                    # Design tokens, variables, typography, reset
│   ├── layout.css                   # Shell, header, rail, workspace, responsive
│   ├── components.css               # Pills, cards, tables, buttons, chips, drawer, toast
│   ├── views.css                    # Flash mode, deep analysis, timeline stream
│   └── visualizations.css           # Network graph SVG and Geospatial map SVG
├── data-adapter/
│   ├── adapter-interface.js         # Interface contract & DataAdapter registry
│   └── default-adapter.js           # Sample/preview data implementation
├── visualizations/
│   ├── graph-renderer.js            # SVG network graph renderer (pan, zoom, layout)
│   └── map-renderer.js              # 2D SVG map projection & 3D globe toggle
├── components/
│   ├── drawer.js                    # Slide-out raw record viewer
│   ├── toast.js                     # Floating toast notification system
│   └── case-switcher.js             # Case picker modal & dropdown selector
├── views/
│   ├── overview-view.js             # Layer 1: Overview
│   ├── network-view.js              # Layer 2: Network Graph & Inspector
│   ├── timeline-view.js             # Layer 3: Timeline Stream
│   ├── map-view.js                  # Layer 4: Geospatial Map
│   ├── evidence-view.js             # Layer 5: Evidence Vault Table
│   ├── flash-view.js                # Layer 6: Flash AI Investigator
│   └── deep-view.js                 # Layer 7: Deep Analysis
├── js/
│   ├── ui-core.js                   # DOM helpers, formatters, and state store
│   └── app.js                       # Main application boot & layer router
└── README.md                        # Documentation
```

---

## 4. How to Run the UI (Standalone)

The package runs out-of-the-box in any modern browser without installing any dependencies:

### Direct File Open
Simply double-click `index.html` or open `file:///path/to/ui-ux/index.html` in Chrome, Firefox, Safari, or Edge.

### Via Any Static File Server
```bash
# Python built-in static server
python -m http.server 8080 --directory ui-ux

# Node.js npx
npx serve ui-ux
```
Then navigate to `http://localhost:8080`.

---

## 5. How Another Project Can Integrate This UI

### Step 1: Copy the `ui-ux/` Folder
Copy the `ui-ux/` directory into your new project's public or frontend directory.

### Step 2: Implement the Data Adapter Contract
The UI communicates with data exclusively through `DataAdapter` methods defined in `data-adapter/adapter-interface.js`:

```javascript
// Example: src/api/my-backend-adapter.js

const MyBackendAdapter = {
  async getHealth() {
    const res = await fetch('/api/health');
    return await res.json();
  },

  async getCorpora() {
    const res = await fetch('/api/cases');
    return await res.json();
  },

  async getCaseGraph(caseKey) {
    const res = await fetch(`/api/cases/${caseKey}/graph`);
    return await res.json();
  },

  async getCaseFinancial(caseKey) {
    const res = await fetch(`/api/cases/${caseKey}/financial`);
    return await res.json();
  },

  async getCaseTimeline(caseKey, limit = 200) {
    const res = await fetch(`/api/cases/${caseKey}/timeline?limit=${limit}`);
    return await res.json();
  },

  async getCaseGeo(caseKey) {
    const res = await fetch(`/api/cases/${caseKey}/geo`);
    return await res.json();
  },

  async getEntityEvidence(caseKey, entityId) {
    const res = await fetch(`/api/cases/${caseKey}/evidence/${encodeURIComponent(entityId)}`);
    return await res.json();
  },

  async submitQuery(caseKey, question, focusEntityId) {
    const res = await fetch('/api/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ case: caseKey, question, focus: focusEntityId })
    });
    return await res.json();
  },

  async runDeepAnalysis(caseKey, question) {
    const res = await fetch(`/api/cases/${caseKey}/deep-analysis`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question })
    });
    return await res.json();
  }
};

// Register your provider with the UI
DataAdapter.setProvider(MyBackendAdapter);
```

### Step 3: Load Your Adapter
Include your adapter script in `index.html` after `data-adapter/adapter-interface.js`:

```html
<script src="data-adapter/adapter-interface.js"></script>
<!-- Replace default-adapter.js with your adapter -->
<script src="path/to/my-backend-adapter.js"></script>
```

---

## 6. Dependencies Required

- **Runtime Dependencies**: `0` (Zero external JS or CSS libraries required).
- **Fonts**: `Fira Code` (400, 500, 600) and `Fira Sans` (300, 400, 500, 600, 700), loaded via Google Fonts CDN in `index.html` or locally hostable.
- **Browser Compatibility**: Any modern browser supporting ES6, CSS Grid, Flexbox, and SVG (Chrome 80+, Firefox 75+, Safari 13+, Edge 80+).
