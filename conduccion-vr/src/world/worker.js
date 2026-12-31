// Hilo de fondo: fabrica los trozos del mapa sin detener el dibujo.
import { Track } from './track.js'; import { run, buffers } from './gen.js';
const t = new Track(); postMessage({ ready: true });
onmessage = ({ data: { id, kind, args } }) => { try { const r = run(t, kind, args); postMessage({ id, r }, buffers(r)); } catch (e) { postMessage({ id, err: String(e?.stack || e) }); } };
