(function () {
  "use strict";

  var messages = document.getElementById("messages");
  var form = document.getElementById("form");
  var input = document.getElementById("input");
  var sendBtn = document.getElementById("send");
  var resetBtn = document.getElementById("reset");
  var suggestionsBox = document.getElementById("suggestions");

  var SUGGESTIONS = [
    "Combien de jours de congés par an ?",
    "Combien d'employés y a-t-il dans le département IT ?",
    "Combien coûte le plan Pro pour 20 utilisateurs sur un an ?",
    "Quand a lieu la maintenance planifiée ?",
    "Quel temps fait-il à Antananarivo ?",
    "Quel est le salaire du directeur général ?"
  ];
  var ROUTES = {
    rag: "Documents",
    mcp: "Outils",
    hybrid: "Documents + outils",
    direct: "Sans outil"
  };

  var busy = false;

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function scrollDown() {
    messages.scrollTop = messages.scrollHeight;
  }

  function addMessage(role, text, extraClass) {
    var wrap = el("div", "msg " + role + (extraClass ? " " + extraClass : ""));
    wrap.appendChild(el("div", "bubble", text));
    messages.appendChild(wrap);
    scrollDown();
    return wrap;
  }

  function addMeta(wrap, data) {
    var meta = el("div", "meta");
    meta.appendChild(el("span", "chip route", ROUTES[data.route] || data.route));
    (data.calls || []).forEach(function (c) {
      var ok = c.status === "ok";
      var label = c.tool + (c.status === "duplicate" ? " (doublon)" : ok ? "" : " (" + c.status + ")");
      meta.appendChild(el("span", "chip" + (ok ? "" : " bad"), label));
    });
    if (data.injections_removed > 0) {
      var n = data.injections_removed;
      meta.appendChild(el("span", "chip warn",
        n + (n > 1 ? " lignes suspectes supprimées" : " ligne suspecte supprimée")));
    }
    meta.appendChild(el("span", "", (data.duration_ms / 1000).toFixed(1) + " s"));
    wrap.appendChild(meta);
  }

  function showTyping() {
    var wrap = el("div", "msg bot typing");
    var bubble = el("div", "bubble");
    bubble.appendChild(document.createTextNode("Réflexion"));
    var dots = el("span", "dots");
    dots.appendChild(el("span", "", "."));
    dots.appendChild(el("span", "", "."));
    dots.appendChild(el("span", "", "."));
    bubble.appendChild(dots);
    wrap.appendChild(bubble);
    messages.appendChild(wrap);
    scrollDown();
    return wrap;
  }

  function setBusy(value) {
    busy = value;
    sendBtn.disabled = value;
    input.disabled = value;
    resetBtn.disabled = value;
    Array.prototype.forEach.call(suggestionsBox.querySelectorAll("button"), function (b) {
      b.disabled = value;
    });
    if (!value) input.focus();
  }

  function renderSuggestions() {
    suggestionsBox.textContent = "";
    var fragment = document.createDocumentFragment();
    SUGGESTIONS.forEach(function (q) {
      var b = el("button", "", q);
      b.type = "button";
      fragment.appendChild(b);
    });
    suggestionsBox.appendChild(fragment);
  }

  function welcome() {
    addMessage("bot",
      "Bonjour ! Je réponds à partir des documents internes de Vahatra Solutions " +
      "et de quelques outils (calcul, base de données, météo). Posez votre question.");
    renderSuggestions();
  }

  function autosize() {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 140) + "px";
  }

  async function requestJson(url, options) {
    var res = await fetch(url, options);
    var data;
    try {
      data = await res.json();
    } catch (e) {
      if (res.ok) throw new Error("Réponse invalide reçue du serveur.");
      data = {};
    }
    if (!data || typeof data !== "object") data = {};
    if (!res.ok) {
      throw new Error(data.error || "Erreur " + res.status);
    }
    return data;
  }

  async function ask(question) {
    question = question.trim();
    if (!question || busy) return;
    suggestionsBox.textContent = "";
    addMessage("user", question);
    input.value = "";
    autosize();
    setBusy(true);
    var typing = showTyping();
    try {
      var data = await requestJson("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question })
      });
      typing.remove();
      var wrap = addMessage("bot", data.answer || "(réponse vide)");
      addMeta(wrap, data);
    } catch (e) {
      typing.remove();
      var message = e.name === "TypeError"
        ? "Impossible de joindre le serveur. Vérifiez qu'il est toujours lancé."
        : e.message;
      addMessage("bot", message || "Une erreur est survenue pendant la requête.", "error");
    } finally {
      setBusy(false);
    }
  }

  async function reset() {
    if (busy) return;
    setBusy(true);
    try {
      await requestJson("/api/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}"
      });
      messages.textContent = "";
      welcome();
    } catch (e) {
      addMessage("bot", e.message || "Impossible de démarrer une nouvelle conversation.", "error");
    } finally {
      setBusy(false);
    }
  }

  suggestionsBox.addEventListener("click", function (e) {
    var button = e.target.closest("button");
    if (button && suggestionsBox.contains(button)) ask(button.textContent);
  });
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    ask(input.value);
  });
  input.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      ask(input.value);
    }
  });
  input.addEventListener("input", autosize);
  resetBtn.addEventListener("click", reset);

  welcome();
  input.focus();
})();
