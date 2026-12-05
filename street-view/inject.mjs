#!/usr/bin/env node
// Put hold-keys.js into every page of the browser gi-remote plays in, keep it
// there across page loads, and show the keys it reports.
//
//   node street-view/inject.mjs
//   open http://127.0.0.1:5175        # the key viewer, in your own browser
//
// The browser must have been started with a debugging port, which
// chrome-with-port.sh does. It stops by itself when that browser has gone.
// Needs Node 22 or newer, and no packages.
//
//   STREET_VIEW_CDP_PORT   the browser's debugging port (9339)
//   STREET_VIEW_KEYS_PORT  the key viewer's port (5175)
//   KEYLOG_URL             also post each key here, in the form the Tetris
//                          key logger takes (http://127.0.0.1:5174/event).
//                          Set it empty for none. A logger that isn't
//                          running is skipped quietly.
//   LOG_LEVEL=DEBUG        say each page injected into
import { readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const cdpPort = Number(process.env.STREET_VIEW_CDP_PORT ?? 9339);
const keysPort = Number(process.env.STREET_VIEW_KEYS_PORT ?? 5175);
const keylogUrl = process.env.KEYLOG_URL ?? 'http://127.0.0.1:5174/event';
const debug = process.env.LOG_LEVEL?.toUpperCase() === 'DEBUG';
const source = readFileSync(join(here, 'hold-keys.js'), 'utf8');
const session = 'sv' + Math.random().toString(36).slice(2, 6);   // the Tetris logger tells pages apart by this

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

// --- The key viewer: one page, and the events as they come (server-sent events).
const viewers = new Set();
createServer((request, response) => {
  const path = request.url.split('?')[0];
  if (path === '/stream') {
    response.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache' });
    response.write(': connected\n\n');
    viewers.add(response);
    request.on('close', () => viewers.delete(response));
  } else if (path === '/' || path === '/keys.html') {
    response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
    response.end(readFileSync(join(here, 'keys.html')));
  } else {
    response.writeHead(404).end();
  }
}).on('error', error => console.error(`inject: no key viewer (${error.message})`))
  .listen(keysPort, '127.0.0.1', () => console.error(`inject: key viewer at http://127.0.0.1:${keysPort}`));
setInterval(() => viewers.forEach(viewer => viewer.write(': keep-alive\n\n')), 15000);

function relay(text) {
  let event;
  try { event = JSON.parse(text); } catch { return; }
  if (!event || typeof event !== 'object') return;
  const line = `data: ${JSON.stringify(event)}\n\n`;
  viewers.forEach(viewer => viewer.write(line));
  if (keylogUrl && (event.type === 'down' || event.type === 'up')) {
    fetch(keylogUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...event, session }),
    }).catch(() => {});
  }
}

// --- The browser: every page gets the script, now and on each load.
const attached = new Map();   // target id -> WebSocket

async function pages() {
  const response = await fetch(`http://127.0.0.1:${cdpPort}/json/list`);
  return (await response.json()).filter(target => target.type === 'page');
}

function attach(target) {
  const socket = new WebSocket(target.webSocketDebuggerUrl);
  attached.set(target.id, socket);
  let id = 0;
  const send = (method, params = {}) => socket.send(JSON.stringify({ id: ++id, method, params }));
  socket.addEventListener('open', () => {
    send('Page.enable');
    send('Runtime.enable');
    send('Runtime.addBinding', { name: '__keylog' });   // the page's line to relay()
    // For every page this tab loads from now on, and for the one it shows already.
    send('Page.addScriptToEvaluateOnNewDocument', { source });
    send('Runtime.evaluate', { expression: source });
    if (debug) console.error(`inject: into ${target.url.slice(0, 80)}`);
  });
  socket.addEventListener('message', message => {
    const data = JSON.parse(message.data);
    if (data.method === 'Runtime.bindingCalled' && data.params.name === '__keylog') relay(data.params.payload);
  });
  socket.addEventListener('close', () => attached.delete(target.id));
  socket.addEventListener('error', () => attached.delete(target.id));
}

let seenBrowser = false;
let misses = 0;
for (;;) {
  try {
    for (const target of await pages()) if (!attached.has(target.id)) attach(target);
    if (!seenBrowser) console.error(`inject: connected to the browser on port ${cdpPort}`);
    seenBrowser = true;
    misses = 0;
  } catch {
    misses += 1;
    if (seenBrowser && misses >= 3) {
      console.error('inject: the browser has gone; stopping');
      process.exit(0);
    }
    if (!seenBrowser && misses >= 60) {
      console.error(`inject: no browser on port ${cdpPort} after 60 seconds`);
      process.exit(1);
    }
  }
  await sleep(1000);
}
