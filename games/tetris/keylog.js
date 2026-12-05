// Sends every key press and release on this page to the server, for the
// viewer at /keys.html. It draws nothing, so GI's view of the game is
// unchanged. Served by plain http.server instead, the posts fail quietly.
(function () {
  function send(type, ev) {
    var body = JSON.stringify({ type: type, key: ev.key, code: ev.code, repeat: ev.repeat, t: Date.now() });
    fetch('/key', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body, keepalive: true })
      .catch(function () {});
  }
  // Capture phase, so we see the key even if the game stops it.
  document.addEventListener('keydown', function (ev) { send('down', ev); }, true);
  document.addEventListener('keyup', function (ev) { send('up', ev); }, true);
})();
