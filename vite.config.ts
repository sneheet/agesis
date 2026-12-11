import { defineConfig, loadEnv, type Plugin, type HmrContext } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import cesiumPlugin from 'vite-plugin-cesium';

// Handle both default and named export variants of vite-plugin-cesium
const cesium = (
  typeof cesiumPlugin === 'function'
    ? cesiumPlugin
    : (cesiumPlugin as unknown as { default: () => Plugin }).default
) as () => Plugin;

/**
 * Custom Vite plugin: suppress full-reload for index.html.
 *
 * When the AEGIS page is served by FastAPI at :8123 (not by Vite), the Vite
 * HMR client inside sub-modules triggers `location.reload()` on `full-reload`
 * events for HTML files. This causes an infinite reload loop because editing
 * index.html (or any file that triggers an HTML reload) sends the browser
 * back to the gate/home screen repeatedly.
 *
 * This plugin tells Vite's HMR server to skip sending `full-reload` when the
 * changed file is index.html, so only `.tsx`/`.ts`/`.css` hot-updates are sent.
 */
function suppressHtmlReload(): Plugin {
  return {
    name: 'aegis-suppress-html-reload',
    handleHotUpdate(ctx: HmrContext) {
      // If the changed file is index.html, return an empty module list
      // to prevent Vite from sending a full-reload to connected clients.
      if (ctx.file.endsWith('.html')) {
        console.log('[aegis] Suppressed HMR full-reload for:', ctx.file);
        return [];
      }
    }
  };
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');

  return {
    plugins: [
      suppressHtmlReload(),
      react(),
      tailwindcss(),
      cesium({ cesiumBaseUrl: 'cesium/' }) // REQUIRED: Handles Cesium static assets, web workers, and third-party libraries
    ],
    define: {
      CESIUM_BASE_URL: JSON.stringify('/cesium/'),
      // Expose AirLabs key safely if needed by the runtime provider
      'import.meta.env.AIRLABS_API_KEY': JSON.stringify(env.AIRLABS_API_KEY || '')
    },
    server: {
      host: '0.0.0.0',
      port: 5173,
      hmr: false,
      cors: true,
      // Disable file watching to guarantee zero unintended full-reloads
      watch: {
        ignored: ['**/*']
      },
      proxy: {
        // OpenSky Network live ADS-B corridor feed
        '/api/opensky': {
          target: 'https://opensky-network.org/api',
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/opensky/, '')
        },

        // Aviationstack primary global live flight API
        '/api/aviationstack': {
          target: 'https://api.aviationstack.com/v1',
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/aviationstack/, '')
        },

        // AirLabs secondary live flight failover API
        '/api/airlabs': {
          target: 'https://airlabs.co/api/v9',
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/airlabs/, '')
        },

        // OpenStreetMap Nominatim geocoding proxy for Universal Location Search
        '/api/nominatim': {
          target: 'https://nominatim.openstreetmap.org',
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/nominatim/, ''),
          headers: {
            'User-Agent': 'NexoraIntelligence/1.0 (tactical-recon)'
          }
        },
        '^/api/(health|corpora|auth|admin|query|entities|relations|evidence|timeline|geo|copilot|graph|security-signals|blockchain|sessions|neo4j|jhalawar|redfort).*': {
          target: 'http://127.0.0.1:9000',
          changeOrigin: false
        }
      }
    }
  };
});
