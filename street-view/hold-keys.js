// Put into Google Maps by inject.mjs. It makes Street View playable by GI,
// which holds a key down and expects to keep moving.
//
// Street View already maps the keys: W and Up step forward, S and Down step
// back, A, D, Left and Right turn for as long as they are held. Two things
// stop GI using them:
//   1. The keys go to the Street View canvas only once it has been clicked.
//      So: keep the keyboard on the canvas.
//   2. A step needs a key press each, and a real keyboard repeats a held key.
//      GI's held key is one key-down with no repeats. So: repeat it here,
//      until the key is released.
//
// It also reports every key to inject.mjs, for the key viewer, through
// window.__keylog, which inject.mjs provides. It draws nothing on the page.
(() => {
  if (window.__holdKeys) return;
  window.__holdKeys = { repeats: 0, held: [] };

  // Google's cookie page comes first in a fresh browser profile. Refuse them.
  if (location.hostname === 'consent.google.com') {
    const refuse = () => [...document.querySelectorAll('button, input[type=submit]')]
      .find(b => /reject all/i.test(b.textContent || b.value || b.getAttribute('aria-label') || ''))?.click();
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', refuse);
    else refuse();
    return;
  }

  const REPEAT_MS = 400;   // Street View takes about a second for a step, and drops presses during one
  const STEP_KEYS = {
    KeyW: { key: 'w', keyCode: 87 },
    KeyS: { key: 's', keyCode: 83 },
    ArrowUp: { key: 'ArrowUp', keyCode: 38 },
    ArrowDown: { key: 'ArrowDown', keyCode: 40 },
  };
  const TURN_KEYS = new Set(['KeyA', 'KeyD', 'ArrowLeft', 'ArrowRight']);
  const held = new Map();   // code -> timer

  function report(event) {
    event.t = Date.now();
    try { window.__keylog?.(JSON.stringify(event)); } catch { /* no viewer: nothing to tell */ }
  }

  const inStreetView = () => /,[\d.]+h[,/]/.test(location.href);
  const canvas = () => [...document.querySelectorAll('canvas')]
    .sort((a, b) => b.offsetWidth * b.offsetHeight - a.offsetWidth * a.offsetHeight)[0];

  function focusCanvas() {
    const view = canvas();
    if (!view || !inStreetView()) return null;
    if (document.activeElement !== view) {
      view.setAttribute('tabindex', '-1');
      view.focus({ preventScroll: true });
    }
    return view;
  }

  function press(code) {
    const view = focusCanvas();
    if (!view) return;
    const { key, keyCode } = STEP_KEYS[code];
    view.dispatchEvent(new KeyboardEvent('keydown', {
      key, code, keyCode, which: keyCode, bubbles: true, cancelable: true, view: window,
    }));
  }

  function release(code) {
    clearInterval(held.get(code));
    held.delete(code);
    window.__holdKeys.held = [...held.keys()];
  }

  window.addEventListener('keydown', event => {
    if (!event.isTrusted) return;
    report({ type: 'down', key: event.key, code: event.code, repeat: event.repeat });
    if (!inStreetView()) return;
    const view = focusCanvas();
    // A key that arrived before the canvas had the keyboard never reached Street View: pass it on.
    const missed = view && event.target !== view;
    if (STEP_KEYS[event.code]) {
      if (missed) press(event.code);
      if (!held.has(event.code)) {
        held.set(event.code, setInterval(() => {
          window.__holdKeys.repeats += 1;
          press(event.code);
          report({ type: 'down', key: event.key, code: event.code, repeat: true });
        }, REPEAT_MS));
        window.__holdKeys.held = [...held.keys()];
      }
    } else if (TURN_KEYS.has(event.code) && missed) {
      view.dispatchEvent(new KeyboardEvent('keydown', {
        key: event.key, code: event.code, keyCode: event.keyCode, which: event.keyCode,
        bubbles: true, cancelable: true, view: window,
      }));
    }
  }, true);

  // No release on the window losing focus: GI's keys come to the page whether
  // or not its window is in front, and its key-up always comes, on a pause too.
  window.addEventListener('keyup', event => {
    if (!event.isTrusted) return;
    report({ type: 'up', key: event.key, code: event.code });
    if (held.has(event.code)) release(event.code);
  }, true);

  setInterval(focusCanvas, 500);

  // Where the drive is, once a second, for the viewer.
  setInterval(() => {
    const at = location.href.match(/@([-\d.]+),([-\d.]+),.*?([\d.]+)h/);
    report({
      type: 'state',
      lat: at ? Number(at[1]) : null,
      lng: at ? Number(at[2]) : null,
      heading: at ? Number(at[3]) : null,
      place: document.title.replace(/ - Google Maps$/, ''),
      streetView: inStreetView(),
      visibility: document.visibilityState,
      repeats: window.__holdKeys.repeats,
    });
  }, 1000);
})();
