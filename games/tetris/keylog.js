// Reports what happens on this page to serve.py, for its log and for the
// viewer at /keys.html: every key press and release, the page loading and
// closing, errors, visibility, and a heartbeat with the game's state once a
// second. It draws nothing, so GI's view of the game is unchanged. Served by
// plain http.server instead, the posts fail quietly.
(function () {
  var session = Math.random().toString(36).slice(2, 8); // tells page loads apart in the log

  function post(ev) {
    ev.session = session;
    ev.t = Date.now();
    var body = JSON.stringify(ev);
    // sendBeacon survives the page closing; fetch is the fallback.
    if (ev.type === 'pagehide' && navigator.sendBeacon) {
      navigator.sendBeacon('/event', new Blob([body], { type: 'application/json' }));
      return;
    }
    fetch('/event', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body, keepalive: true })
      .catch(function () {});
  }

  // Keys, in the capture phase so we see them even if the game stops them.
  function key(type) {
    return function (ev) { post({ type: type, key: ev.key, code: ev.code, repeat: ev.repeat }); };
  }
  document.addEventListener('keydown', key('down'), true);
  document.addEventListener('keyup', key('up'), true);

  // Count animation frames: the game draws on requestAnimationFrame, which
  // Chrome stops while the window is hidden, so 0 fps means a frozen game.
  var frames = 0;
  var raf = window.requestAnimationFrame;
  if (raf) {
    window.requestAnimationFrame = function (cb, el) {
      return raf.call(window, function (ts) { frames++; cb(ts); }, el);
    };
  }

  function state() {
    return {
      playing: !!window.playing,
      score: typeof window.score === 'number' ? window.score : null,
      rows: typeof window.rows === 'number' ? window.rows : null,
      visibility: document.visibilityState,
      focused: document.hasFocus(),
      width: window.innerWidth,
      height: window.innerHeight
    };
  }

  window.addEventListener('error', function (ev) {
    post({ type: 'error', message: String(ev.message), source: ev.filename + ':' + ev.lineno + ':' + ev.colno,
           stack: ev.error && ev.error.stack ? String(ev.error.stack).slice(0, 2000) : null });
  });
  window.addEventListener('unhandledrejection', function (ev) {
    post({ type: 'error', message: 'unhandled rejection: ' + String(ev.reason) });
  });
  document.addEventListener('visibilitychange', function () { post({ type: 'visibility', state: state() }); });
  window.addEventListener('focus', function () { post({ type: 'focus', focused: true }); });
  window.addEventListener('blur', function () { post({ type: 'focus', focused: false }); });
  window.addEventListener('pagehide', function (ev) { post({ type: 'pagehide', persisted: ev.persisted, state: state() }); });
  window.addEventListener('load', function () { post({ type: 'load', userAgent: navigator.userAgent, state: state() }); });

  // Heartbeat, with game start and game over picked out of it.
  var wasPlaying = false;
  var last = Date.now();
  setInterval(function () {
    var now = Date.now();
    var s = state();
    s.fps = Math.round(frames * 1000 / Math.max(1, now - last));
    frames = 0;
    last = now;
    if (s.playing !== wasPlaying) {
      post({ type: s.playing ? 'game_start' : 'game_over', state: s });
      wasPlaying = s.playing;
    }
    post({ type: 'heartbeat', state: s });
  }, 1000);
})();
