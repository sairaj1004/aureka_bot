/* Embed: <script src="https://HOST/widget.js" data-api="https://HOST" defer></script> */
(function () {
  var s = document.currentScript, api = (s && s.dataset.api) || "", sid = null;
  var css = "#au-w{position:fixed;right:16px;bottom:16px;font:14px system-ui,sans-serif;z-index:99999}#au-b{background:#6a1b6f;color:#fff;border:0;border-radius:24px;padding:12px 18px;cursor:pointer}#au-p{display:none;width:340px;max-width:92vw;height:460px;background:#fff;border:1px solid #ccc;border-radius:12px;flex-direction:column;overflow:hidden;box-shadow:0 4px 20px #0003}#au-m{flex:1;overflow:auto;padding:10px}#au-m div{margin:6px 0;white-space:pre-wrap}.au-u{text-align:right}.au-u span{background:#eee;padding:6px 10px;border-radius:10px;display:inline-block}.au-s{font-size:12px;color:#555}#au-f{display:flex;border-top:1px solid #ddd}#au-i{flex:1;border:0;padding:10px}#au-f button{border:0;background:none;padding:0 10px;cursor:pointer}";
  var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  var w = document.createElement("div"); w.id = "au-w";
  w.innerHTML = '<div id="au-p"><div id="au-m" aria-live="polite"></div><form id="au-f"><input id="au-i" placeholder="Ask in English, Hindi or Hinglish" maxlength="500" autocomplete="off"><button type="button" id="au-v" title="Voice">🎤</button><button>Send</button></form></div><button id="au-b">Ask AU</button>';
  document.body.appendChild(w);
  var p = w.querySelector("#au-p"), m = w.querySelector("#au-m"), i = w.querySelector("#au-i");
  function add(cls, text) { var d = document.createElement("div"); d.className = cls; if (cls === "au-u") { var sp = document.createElement("span"); sp.textContent = text; d.appendChild(sp); } else d.textContent = text; m.appendChild(d); m.scrollTop = m.scrollHeight; return d; }
  w.querySelector("#au-b").onclick = function () { p.style.display = p.style.display === "flex" ? "none" : "flex"; };
  w.querySelector("#au-f").onsubmit = function (e) {
    e.preventDefault(); var q = i.value.trim(); if (!q) return; i.value = ""; add("au-u", q);
    fetch(api + "/v1/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: q, session_id: sid }) })
      .then(function (r) { return r.json(); }).then(function (d) {
        sid = d.session_id || sid; var b = add("au-a", d.answer || d.error);
        (d.citations || []).concat(d.links || []).forEach(function (c, n) { var a = document.createElement("a"); a.href = c.url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.className = "au-s"; a.textContent = (c.n ? "[" + c.n + "] " : "") + (c.title || c.url); b.appendChild(document.createElement("br")); b.appendChild(a); });
      }).catch(function () { add("au-a", "Sorry, something went wrong."); });
  };
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition, v = w.querySelector("#au-v");
  if (!SR) v.style.display = "none"; else v.onclick = function () { var r = new SR(); r.lang = "hi-IN"; r.onresult = function (e) { i.value = e.results[0][0].transcript; }; r.start(); };
})();
