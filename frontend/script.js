// CaseZero frontend. The backend serves this page, so API calls use relative URLs.
const API = "/api";
let token = localStorage.getItem("cz_token");
let currentUser = null;
let suspects = [];
let selectedSuspect = null;
let registerMode = false;
let simulateOn = false;

const $ = (id) => document.getElementById(id);

// ---------------------------------------------------------------- API helper
async function api(path, method = "GET", body = null) {
  const options = { method, headers: { "Content-Type": "application/json" } };
  if (token) options.headers["Authorization"] = "Bearer " + token;
  if (body) options.body = JSON.stringify(body);
  const response = await fetch(API + path, options);
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && token) { logout(); throw new Error("Please log in again."); }
  if (!response.ok) {
    let detail = data.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => d.msg.replace("Value error, ", "")).join(". ");
    throw new Error(detail || "Request failed (" + response.status + ")");
  }
  return data;
}

// ---------------------------------------------------------------------- auth
function setMode(register) {
  registerMode = register;
  $("tab-login").classList.toggle("active", !register);
  $("tab-register").classList.toggle("active", register);
  $("auth-name").classList.toggle("hidden", !register);
  $("auth-submit").textContent = register ? "Create account" : "Log in";
  $("auth-error").textContent = "";
}

async function submitAuth() {
  $("auth-error").textContent = "";
  const email = $("auth-email").value.trim();
  const password = $("auth-password").value;
  try {
    const result = registerMode
      ? await api("/auth/register", "POST", { email, password, name: $("auth-name").value })
      : await api("/auth/login", "POST", { email, password });
    token = result.access_token;
    localStorage.setItem("cz_token", token);
    currentUser = result.user;
    startGame();
  } catch (err) {
    $("auth-error").textContent = err.message;
  }
}

function logout() {
  token = null;
  currentUser = null;
  localStorage.removeItem("cz_token");
  $("game-view").classList.add("hidden");
  $("auth-view").classList.remove("hidden");
}

// ---------------------------------------------------------------------- game
async function startGame() {
  $("auth-view").classList.add("hidden");
  $("game-view").classList.remove("hidden");
  $("user-label").textContent = currentUser.name + " (" + currentUser.role + ")";
  $("admin-panel").classList.toggle("hidden", currentUser.role !== "admin");
  try {
    const [caseData, suspectData, locations] = await Promise.all([
      api("/case"), api("/suspects"), api("/locations"),
    ]);
    $("case-title").textContent = caseData.title;
    $("case-description").textContent = caseData.description;
    $("case-location").textContent = "Location: " + caseData.location;
    suspects = suspectData;
    renderSuspects();
    renderLocations(locations);
    await Promise.all([loadClues(), loadHistory()]);
  } catch (err) {
    alert(err.message);
  }
}

function renderLocations(locations) {
  $("locations").innerHTML = "";
  locations.forEach((loc) => {
    const btn = document.createElement("button");
    btn.textContent = loc;
    btn.onclick = () => investigate(loc);
    $("locations").appendChild(btn);
  });
}

async function investigate(location) {
  try {
    const result = await api("/investigate", "POST", { location });
    $("investigate-message").textContent = result.message;
    if (result.clue) await loadClues();
  } catch (err) {
    $("investigate-message").textContent = err.message;
  }
}

async function loadClues() {
  const clues = await api("/clues/discovered");
  const list = $("clues");
  list.innerHTML = "";
  if (clues.length === 0) {
    list.innerHTML = '<li class="muted">No evidence yet. Investigate a location.</li>';
    return;
  }
  clues.forEach((c) => {
    const li = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = c.title;
    const desc = document.createElement("span");
    desc.textContent = c.description;
    li.append(title, desc);
    list.appendChild(li);
  });
}

// ------------------------------------------------------------- interrogation
function renderSuspects() {
  const box = $("suspects");
  box.innerHTML = "";
  $("accuse-select").innerHTML = "";
  suspects.forEach((s) => {
    const card = document.createElement("button");
    card.className = "suspect";
    card.id = "suspect-" + s.id;
    const name = document.createElement("b");
    name.textContent = s.name;
    const occupation = document.createElement("small");
    occupation.textContent = s.occupation;
    const alibi = document.createElement("small");
    alibi.textContent = "Alibi: " + s.alibi;
    card.append(name, occupation, alibi);
    card.onclick = () => selectSuspect(s);
    box.appendChild(card);

    const option = document.createElement("option");
    option.value = s.id;
    option.textContent = s.name;
    $("accuse-select").appendChild(option);
  });
}

async function selectSuspect(s) {
  selectedSuspect = s;
  document.querySelectorAll(".suspect").forEach((el) => el.classList.remove("active"));
  $("suspect-" + s.id).classList.add("active");
  $("chat-title").textContent = "Questioning: " + s.name;
  $("question").disabled = false;
  $("ask").disabled = false;
  $("chat").innerHTML = "";
  try {
    const past = await api("/conversations/" + s.id);
    past.forEach((m) => { addBubble("you", m.question); addBubble("them", m.answer); });
  } catch (err) { /* history is optional */ }
}

function addBubble(who, text, note) {
  const div = document.createElement("div");
  div.className = "bubble " + who;
  div.textContent = text;
  if (note) {
    const small = document.createElement("small");
    small.textContent = note;
    div.appendChild(small);
  }
  $("chat").appendChild(div);
  $("chat").scrollTop = $("chat").scrollHeight;
}

async function askSuspect() {
  const question = $("question").value.trim();
  if (!selectedSuspect) return;
  $("ask-message").textContent = "";
  if (question.length < 3) { $("ask-message").textContent = "Type a question first."; return; }
  addBubble("you", question);
  $("question").value = "";
  $("ask").disabled = true;
  $("ask-message").textContent = selectedSuspect.name + " is thinking…";
  try {
    const result = await api("/ask", "POST", { suspect_id: selectedSuspect.id, question });
    addBubble("them", result.answer, result.used_fallback ? "(standard answer: AI unavailable)" : null);
    $("ask-message").textContent = "";
  } catch (err) {
    $("ask-message").textContent = err.message;
  } finally {
    $("ask").disabled = false;
  }
}

// ---------------------------------------------------------------- hint/accuse
async function getHint() {
  $("hint-text").textContent = "Thinking…";
  try {
    const result = await api("/hint", "POST");
    $("hint-text").textContent = result.hint;
  } catch (err) {
    $("hint-text").textContent = err.message;
  }
}

async function accuse() {
  const id = parseInt($("accuse-select").value, 10);
  const box = $("accuse-result");
  try {
    const r = await api("/accuse", "POST", { suspect_id: id });
    box.className = "result " + (r.correct ? "good" : "bad");
    box.textContent = r.correct
      ? r.message + " Culprit: " + r.suspect + ". Motive: " + r.motive + " " + r.explanation + " Score: " + r.score
      : r.message;
    await loadHistory();
  } catch (err) {
    box.className = "result bad";
    box.textContent = err.message;
  }
}

async function loadHistory() {
  const rows = await api("/history");
  const list = $("history");
  list.innerHTML = "";
  if (rows.length === 0) { list.innerHTML = '<li class="muted">No accusations yet.</li>'; return; }
  rows.forEach((h) => {
    const li = document.createElement("li");
    li.className = h.correct ? "ok" : "bad";
    li.textContent = h.date + " – " + h.suspect + " – " + (h.correct ? "correct, score " + h.score : "wrong");
    list.appendChild(li);
  });
}

// --------------------------------------------------------------------- admin
async function showMetrics() {
  try {
    const data = await api("/admin/metrics");
    simulateOn = data.simulate_ai_failure;
    $("admin-simulate").textContent = "Simulate AI failure: " + (simulateOn ? "ON" : "OFF");
    $("admin-output").textContent = data.metrics
      .map((m) => m.category.toUpperCase() + " " + m.name + "\n  value: " + m.value +
        "\n  alert when: " + m.threshold_text + "\n  breached: " + m.breached)
      .join("\n\n");
  } catch (err) { $("admin-output").textContent = err.message; }
}

async function testAlert() {
  try {
    const r = await api("/admin/test-alert", "POST");
    $("admin-output").textContent = r.telegram_sent ? "Telegram message sent." : "Telegram NOT sent. Check .env.";
  } catch (err) { $("admin-output").textContent = err.message; }
}

async function toggleSimulate() {
  try {
    await api("/admin/simulate-ai-failure", "POST", { enabled: !simulateOn });
    await showMetrics();
  } catch (err) { $("admin-output").textContent = err.message; }
}

// -------------------------------------------------------------------- wiring
$("tab-login").onclick = () => setMode(false);
$("tab-register").onclick = () => setMode(true);
$("auth-submit").onclick = submitAuth;
$("auth-password").addEventListener("keydown", (e) => { if (e.key === "Enter") submitAuth(); });
$("logout").onclick = logout;
$("ask").onclick = askSuspect;
$("question").addEventListener("keydown", (e) => { if (e.key === "Enter") askSuspect(); });
$("hint-btn").onclick = getHint;
$("accuse-btn").onclick = accuse;
$("admin-test").onclick = testAlert;
$("admin-simulate").onclick = toggleSimulate;
$("admin-metrics").onclick = showMetrics;

(async function init() {
  if (!token) return;
  try {
    currentUser = await api("/auth/me");
    startGame();
  } catch (err) { logout(); }
})();
