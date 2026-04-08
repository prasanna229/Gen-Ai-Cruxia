const config = window.__CRUXIA_CONFIG__ || {};
const apiBase = (config.API_BASE || "").replace(/\/$/, "");

const defaultChatMessages = [
  {
    role: "assistant",
    content:
      "Ask for a task, note, or calendar change in plain language.",
    meta: "Command ready",
  },
];

const state = {
  apiBase,
  chatMessages: [...defaultChatMessages],
  activePomodoro: null,
  pomodoroResult: null,
  timerInterval: null,
};

const elements = {
  apiBase: document.getElementById("api-base"),
  body: document.body,
  healthPill: document.getElementById("health-pill"),
  overlays: Array.from(document.querySelectorAll(".window-overlay")),
  openButtons: Array.from(document.querySelectorAll("[data-open-window]")),
  closeButtons: Array.from(document.querySelectorAll("[data-close-window]")),
  navButtons: Array.from(document.querySelectorAll("[data-nav-target]")),
  chatFeed: document.getElementById("chat-feed"),
  chatForm: document.getElementById("chat-form"),
  chatInput: document.getElementById("chat-input"),
  clearChat: document.getElementById("clear-chat"),
  promptChips: Array.from(document.querySelectorAll(".prompt-chip")),
  pomodoroForm: document.getElementById("pomodoro-form"),
  pomodoroTitle: document.getElementById("pomodoro-title"),
  pomodoroDuration: document.getElementById("pomodoro-duration"),
  pomodoroChecklist: document.getElementById("pomodoro-checklist"),
  pomodoroState: document.getElementById("pomodoro-state"),
  timerValue: document.getElementById("timer-value"),
  timerSubtitle: document.getElementById("timer-subtitle"),
  focusTitle: document.getElementById("focus-title"),
  finishPomodoro: document.getElementById("finish-pomodoro"),
  pomodoroResult: document.getElementById("pomodoro-result"),
  focusStage: document.getElementById("focus-stage"),
  focusStageMood: document.getElementById("focus-stage-mood"),
  heroTimerValue: document.getElementById("hero-timer-value"),
  heroTimerStatus: document.getElementById("hero-timer-status"),
  revealItems: Array.from(document.querySelectorAll(".reveal, .cta-section")),
};


async function apiRequest(path, options = {}) {
  if (!state.apiBase) {
    const error = new Error("The workspace API base is not configured.");
    error.code = "missing_api_base";
    throw error;
  }

  const response = await fetch(`${state.apiBase}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const body = await response.text();
    const error = new Error(`Request failed with status ${response.status}`);
    error.status = response.status;
    error.body = body;
    throw error;
  }

  return response.json();
}


function hydratePomodoroSession(session) {
  if (!session) {
    return null;
  }

  const remainingSeconds = Math.max(0, Number(session.remaining_seconds) || 0);

  return {
    ...session,
    clientDeadlineMs: Date.now() + remainingSeconds * 1000,
  };
}


function normalizeChatContent(content) {
  return String(content ?? "")
    .replace(/\r\n/g, "\n")
    .replace(/\*\*(.*?)\*\*/g, "$1")
    .replace(/__(.*?)__/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}


function formatApiBaseLabel(apiBaseValue) {
  if (!apiBaseValue) {
    return "Setup needed";
  }

  try {
    const parsed = new URL(apiBaseValue);
    if (["localhost", "127.0.0.1", "0.0.0.0"].includes(parsed.hostname)) {
      return "Local workspace mode";
    }
    return "Connected workspace mode";
  } catch {
    return "Workspace mode ready";
  }
}


function describeHealthState(data) {
  if (!data) {
    return "Checking system...";
  }

  return data.status === "healthy" ? "System ready" : "System needs attention";
}


function describeSystemMode(data) {
  const environment = String(data?.environment || "").toLowerCase();

  if (environment === "production") {
    return "Connected workspace mode";
  }

  if (environment === "development" || environment === "local") {
    return "Local workspace mode";
  }

  return formatApiBaseLabel(state.apiBase);
}


function describeIntentMeta(intent) {
  switch (intent) {
    case "task":
      return "Task update";
    case "calendar":
      return "Calendar update";
    case "data":
      return "Notes update";
    case "parallel":
      return "Workspace update";
    case "system":
      return "System message";
    default:
      return "Workspace reply";
  }
}


function classifyApiError(error) {
  if (error?.code === "missing_api_base") {
    return {
      healthLabel: "API not configured",
      modeLabel: "Setup needed",
      chatMessage:
        "This deployment is missing the workspace API URL. Set CRUXIA_API_BASE to the live backend before using commands or the timer.",
      chatMeta: "Configuration issue",
      alertMessage:
        "This deployment is missing the workspace API URL. Set CRUXIA_API_BASE first.",
    };
  }

  if (error?.status === 404) {
    return {
      healthLabel: "Wrong API target",
      modeLabel: "API route mismatch",
      chatMessage:
        "The configured API URL is reachable, but it is not serving the Cruxia backend. Point CRUXIA_API_BASE to the correct service.",
      chatMeta: "Deployment issue",
      alertMessage:
        "The configured API URL is reachable, but it is not serving the Cruxia backend.",
    };
  }

  return {
    healthLabel: "Service unavailable",
    modeLabel: formatApiBaseLabel(state.apiBase),
    chatMessage:
      "The workspace service is not responding yet. You can still review the pages, but live commands and timer actions need the service running.",
    chatMeta: "Service check",
    alertMessage:
      "The workspace service is not responding. Check that the backend is running and reachable.",
  };
}


function openWindow(id) {
  const overlay = document.getElementById(id);
  if (!overlay) {
    return;
  }

  overlay.classList.add("open");
  overlay.setAttribute("aria-hidden", "false");
  document.body.style.overflow = "hidden";
}


function closeAllWindows() {
  elements.overlays.forEach((overlay) => {
    overlay.classList.remove("open");
    overlay.setAttribute("aria-hidden", "true");
  });
  document.body.style.overflow = "";
}


function navigateTo(target) {
  if (!target) {
    return;
  }
  window.location.href = target;
}


async function loadHealth() {
  if (elements.apiBase) {
    elements.apiBase.textContent = formatApiBaseLabel(state.apiBase);
  }

  if (!elements.healthPill) {
    return;
  }

  try {
    const data = await apiRequest("/health");
    elements.healthPill.textContent = describeHealthState(data);
    if (elements.apiBase) {
      elements.apiBase.textContent = describeSystemMode(data);
    }
  } catch (error) {
    const failure = classifyApiError(error);
    elements.healthPill.textContent = failure.healthLabel;
    if (elements.apiBase) {
      elements.apiBase.textContent = failure.modeLabel;
    }
    if (elements.chatFeed) {
      addChatMessage(
        "assistant",
        failure.chatMessage,
        failure.chatMeta
      );
    }
  }
}


function renderChat() {
  if (!elements.chatFeed) {
    return;
  }

  elements.chatFeed.innerHTML = "";

  for (const message of state.chatMessages) {
    const item = document.createElement("article");
    item.className = `chat-message ${message.role}`;

    const body = document.createElement("div");
    body.className = "chat-body";
    body.textContent = normalizeChatContent(message.content);
    item.appendChild(body);

    if (message.meta) {
      const meta = document.createElement("small");
      meta.className = "chat-meta";
      meta.textContent = message.meta;
      item.appendChild(meta);
    }

    elements.chatFeed.appendChild(item);
  }

  elements.chatFeed.scrollTop = elements.chatFeed.scrollHeight;
}


function addChatMessage(role, content, meta = "") {
  state.chatMessages.push({ role, content, meta });
  renderChat();
}


async function handleChatSubmit(event) {
  event.preventDefault();
  const prompt = elements.chatInput?.value.trim();
  if (!prompt) {
    return;
  }

  addChatMessage("user", prompt, "Request");
  elements.chatInput.value = "";
  addChatMessage("assistant", "Working on that now...", "In progress");

  try {
    const payload = await apiRequest("/chat/", {
      method: "POST",
      body: JSON.stringify({ message: prompt }),
    });

    state.chatMessages.pop();
    addChatMessage("assistant", payload.response, describeIntentMeta(payload.intent));
  } catch (error) {
    const failure = classifyApiError(error);
    state.chatMessages.pop();
    addChatMessage(
      "assistant",
      failure.alertMessage,
      failure.chatMeta
    );
  }
}


function playAudio(base64Audio) {
  if (!base64Audio) {
    return;
  }

  const audio = new Audio(`data:audio/mp3;base64,${base64Audio}`);
  audio.play().catch(() => {});
}


function clearTimer() {
  if (state.timerInterval) {
    window.clearInterval(state.timerInterval);
    state.timerInterval = null;
  }
}


function getPomodoroResultVariant(result) {
  if (!result || !result.total_items) {
    return "progress";
  }

  if (result.completed_items === result.total_items) {
    return "success";
  }

  if (result.completed_items <= 1 && result.completed_items < result.total_items) {
    return "underused";
  }

  return "progress";
}


function renderPomodoroResult(result) {
  if (!elements.pomodoroResult) {
    return;
  }

  if (!result) {
    elements.pomodoroResult.className = "focus-result hidden";
    elements.pomodoroResult.innerHTML = "";
    return;
  }

  const variant = getPomodoroResultVariant(result);
  const heroEmoji =
    variant === "success"
      ? "😄"
      : variant === "underused"
        ? "😕"
        : "🙂";
  const reactionLine =
    variant === "success"
      ? "Strong finish"
      : variant === "underused"
        ? "Reset and tighten the next pass"
        : "Steady progress";

  elements.pomodoroResult.className = `focus-result ${variant}`;
  elements.pomodoroResult.innerHTML = `
    <div class="focus-result-emoji">${heroEmoji}</div>
    <div class="focus-result-band">${reactionLine}</div>
    <strong>${result.rating_headline}</strong>
    <p>${result.feedback_message}</p>
    <p class="focus-result-meta">Completed ${result.completed_items} of ${result.total_items} checklist items.</p>
  `;
}


function currentChecklistPayload() {
  const checkboxes = Array.from(document.querySelectorAll(".checklist-item input[type='checkbox']"));

  if (!checkboxes.length) {
    return state.activePomodoro?.checklist || [];
  }

  return checkboxes.map((checkbox) => ({
    title: checkbox.dataset.title,
    done: checkbox.checked,
  }));
}


async function syncPomodoroProgress() {
  if (!state.activePomodoro || state.activePomodoro.status !== "active") {
    return;
  }

  try {
    const payload = await apiRequest(`/pomodoro/${state.activePomodoro.id}/progress`, {
      method: "PUT",
      body: JSON.stringify({ checklist: currentChecklistPayload() }),
    });
    state.activePomodoro = hydratePomodoroSession(payload);
  } catch (error) {
    console.error(error);
  }
}


function renderPomodoroChecklist() {
  if (!elements.pomodoroChecklist) {
    return;
  }

  if (!state.activePomodoro) {
    elements.pomodoroChecklist.className = "focus-checklist empty";
    elements.pomodoroChecklist.textContent = "No active checklist yet.";
    return;
  }

  elements.pomodoroChecklist.className = "focus-checklist";
  elements.pomodoroChecklist.innerHTML = "";

  for (const item of state.activePomodoro.checklist) {
    const row = document.createElement("div");
    row.className = "checklist-item";

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = Boolean(item.done);
    checkbox.dataset.title = item.title;
    checkbox.addEventListener("change", syncPomodoroProgress);

    const label = document.createElement("label");
    label.textContent = item.title;

    row.appendChild(checkbox);
    row.appendChild(label);
    elements.pomodoroChecklist.appendChild(row);
  }
}


function formatSeconds(seconds) {
  const safe = Math.max(0, Number(seconds) || 0);
  const mins = String(Math.floor(safe / 60)).padStart(2, "0");
  const secs = String(safe % 60).padStart(2, "0");
  return `${mins}:${secs}`;
}


function getSelectedPomodoroDurationMinutes() {
  return Math.max(1, Number(elements.pomodoroDuration?.value || 25));
}


function setFocusStageStatus(status, mood) {
  if (elements.focusStage) {
    elements.focusStage.dataset.status = status;
  }

  if (elements.focusStageMood) {
    elements.focusStageMood.textContent = mood;
  }
}


function renderPomodoroPreview(remainingSeconds, status) {
  if (!elements.heroTimerValue && !elements.heroTimerStatus) {
    return;
  }

  if (!state.activePomodoro) {
    const idleSeconds = getSelectedPomodoroDurationMinutes() * 60;
    if (elements.heroTimerValue) {
      elements.heroTimerValue.textContent = formatSeconds(idleSeconds);
    }
    if (elements.heroTimerStatus) {
      elements.heroTimerStatus.textContent = "Timer ready.";
    }
    return;
  }

  if (status === "completed") {
    if (elements.heroTimerValue) {
      elements.heroTimerValue.textContent = "Done";
    }
  if (elements.heroTimerStatus) {
      elements.heroTimerStatus.textContent = "Last session finished. Start another round.";
    }
    return;
  }

  if (elements.heroTimerValue) {
    elements.heroTimerValue.textContent = formatSeconds(remainingSeconds);
  }
  if (elements.heroTimerStatus) {
    elements.heroTimerStatus.textContent = `Sprint running: ${state.activePomodoro.title}`;
  }
}


function renderPomodoroState() {
  if (!state.activePomodoro) {
    clearTimer();
    if (elements.focusTitle) {
      elements.focusTitle.textContent = elements.pomodoroTitle?.value.trim() || "Focus Session";
    }
    if (elements.pomodoroState) {
      elements.pomodoroState.textContent = "Idle";
      elements.pomodoroState.className = "focus-state idle";
    }
    if (elements.timerValue) {
      elements.timerValue.textContent = formatSeconds(getSelectedPomodoroDurationMinutes() * 60);
    }
    if (elements.timerSubtitle) {
      elements.timerSubtitle.textContent = "Add 1 to 5 checklist items and start when ready.";
    }
    renderPomodoroChecklist();
    renderPomodoroResult(state.pomodoroResult);
    renderPomodoroPreview(null, "idle");
    setFocusStageStatus("idle", "Ready when you are.");
    return;
  }

  if (elements.focusTitle) {
    elements.focusTitle.textContent = state.activePomodoro.title;
  }

  renderPomodoroChecklist();

  if (state.activePomodoro.status === "completed") {
    clearTimer();
    const result = state.activePomodoro.result;
    const variant = getPomodoroResultVariant(result);

    if (elements.pomodoroState) {
      elements.pomodoroState.textContent = "Closed";
      elements.pomodoroState.className = "focus-state done";
    }
    if (elements.timerValue) {
      elements.timerValue.textContent = "Done";
    }
    if (elements.timerSubtitle) {
      elements.timerSubtitle.textContent =
        variant === "success"
          ? "Session complete. Good finish."
          : variant === "underused"
            ? "Session complete. Make the next round smaller."
            : "Session complete. Review what is left and reset when ready.";
    }
    renderPomodoroPreview(0, "completed");
    renderPomodoroResult(result);
    setFocusStageStatus(
      variant === "success" ? "celebrate" : variant === "underused" ? "sad" : "done",
      variant === "success"
        ? "Excellent finish."
        : variant === "underused"
          ? "This round slipped. Tighten the next one."
          : "Solid pass. Review what is left and go again."
    );
    return;
  }

  if (elements.pomodoroState) {
    elements.pomodoroState.textContent = "Running";
    elements.pomodoroState.className = "focus-state live";
  }

  renderPomodoroResult(state.pomodoroResult);

  const tick = () => {
    const diffMs = state.activePomodoro.clientDeadlineMs - Date.now();
    const remainingSeconds = Math.max(0, Math.ceil(diffMs / 1000));

    if (elements.timerValue) {
      elements.timerValue.textContent = formatSeconds(remainingSeconds);
    }

    if (elements.timerSubtitle) {
      elements.timerSubtitle.textContent =
        remainingSeconds <= 60
          ? "Final minute. Close the session cleanly."
          : "Timer is running. Stay with the checklist until it closes.";
    }

    renderPomodoroPreview(remainingSeconds, "active");
    setFocusStageStatus(
      "live",
      remainingSeconds <= 60
        ? "Final minute. Keep going."
        : "In progress. Stay with the timer."
    );

    if (remainingSeconds <= 0) {
      clearTimer();
      finishPomodoro();
    }
  };

  clearTimer();
  tick();
  state.timerInterval = window.setInterval(tick, 1000);
}


async function loadActivePomodoro() {
  try {
    const payload = await apiRequest("/pomodoro/active");
    state.activePomodoro = hydratePomodoroSession(payload.session);
    renderPomodoroState();
  } catch (error) {
    console.error(error);
  }
}


async function startPomodoro(event) {
  event.preventDefault();

  const checklistInputs = Array.from(document.querySelectorAll(".pomodoro-item-input"))
    .map((input) => input.value.trim())
    .filter(Boolean)
    .slice(0, 5);

  if (!checklistInputs.length) {
    window.alert("Add at least one checklist item before starting the timer.");
    return;
  }

  const checklist = checklistInputs.map((item) => ({ title: item, done: false }));

  try {
    const payload = await apiRequest("/pomodoro/start", {
      method: "POST",
      body: JSON.stringify({
        title: elements.pomodoroTitle?.value.trim() || "Focus Session",
        duration_minutes: Number(elements.pomodoroDuration?.value || 25),
        checklist,
      }),
    });

    state.activePomodoro = hydratePomodoroSession(payload.session);
    state.pomodoroResult = null;
    renderPomodoroState();
    playAudio(payload.audio_base64);

    if (elements.focusStage) {
      elements.focusStage.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  } catch (error) {
    const failure = classifyApiError(error);
    window.alert(`Could not start the focus timer. ${failure.alertMessage}`);
  }
}


async function finishPomodoro() {
  if (!state.activePomodoro) {
    return;
  }

  try {
    const payload = await apiRequest(`/pomodoro/${state.activePomodoro.id}/finish`, {
      method: "POST",
      body: JSON.stringify({ checklist: currentChecklistPayload() }),
    });

    state.activePomodoro = hydratePomodoroSession(payload.session);
    state.pomodoroResult = payload.session.result;
    renderPomodoroState();
    playAudio(payload.audio_base64);
  } catch (error) {
    const failure = classifyApiError(error);
    window.alert(`Could not finish the focus timer. ${failure.alertMessage}`);
  }
}


function setupRevealAnimations() {
  if (!elements.revealItems.length) {
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("in-view");
        }
      });
    },
    { threshold: 0.16 }
  );

  elements.revealItems.forEach((item) => observer.observe(item));
}


function bindEvents() {
  elements.openButtons.forEach((button) => {
    button.addEventListener("click", () => openWindow(button.dataset.openWindow));
  });

  elements.closeButtons.forEach((button) => {
    button.addEventListener("click", closeAllWindows);
  });

  elements.navButtons.forEach((button) => {
    button.addEventListener("click", () => navigateTo(button.dataset.navTarget));
  });

  elements.overlays.forEach((overlay) => {
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) {
        closeAllWindows();
      }
    });
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeAllWindows();
    }
  });

  if (elements.chatForm) {
    elements.chatForm.addEventListener("submit", handleChatSubmit);
  }

  if (elements.clearChat) {
    elements.clearChat.addEventListener("click", () => {
      state.chatMessages = [...defaultChatMessages];
      renderChat();
    });
  }

  elements.promptChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      if (!elements.chatInput) {
        return;
      }
      elements.chatInput.value = chip.dataset.prompt || "";
      elements.chatInput.focus();
    });
  });

  if (elements.pomodoroForm) {
    elements.pomodoroForm.addEventListener("submit", startPomodoro);
  }

  if (elements.finishPomodoro) {
    elements.finishPomodoro.addEventListener("click", finishPomodoro);
  }

  if (elements.pomodoroTitle) {
    elements.pomodoroTitle.addEventListener("input", () => {
      if (!state.activePomodoro) {
        renderPomodoroState();
      }
    });
  }

  if (elements.pomodoroDuration) {
    elements.pomodoroDuration.addEventListener("change", () => {
      if (!state.activePomodoro) {
        renderPomodoroState();
      }
    });
  }
}


function init() {
  renderChat();
  renderPomodoroState();
  bindEvents();
  setupRevealAnimations();
  loadHealth();
  loadActivePomodoro();
}


init();
