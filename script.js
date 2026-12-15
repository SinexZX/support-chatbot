const messages = document.getElementById("chat-messages");
const input = document.getElementById("user-input");
const sendButton = document.getElementById("send-button");
const typing = document.getElementById("typing-indicator");
const clearButton = document.getElementById("clear-chat");
const newChatButton = document.getElementById("new-chat");
const welcomeCard = document.getElementById("welcome-card");
const toast = document.getElementById("toast");

let token = localStorage.getItem("support_token");
let sessionId = Number(localStorage.getItem("support_session")) || null;
let busy = false;
let toastTimer;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 2600);
}

async function request(url, options = {}, retry = true) {
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    }
  });

  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }

  if (response.status === 401 && retry) {
    localStorage.removeItem("support_token");
    localStorage.removeItem("support_session");
    token = null;
    sessionId = null;
    await createGuest();
    return request(url, options, false);
  }

  if (!response.ok) {
    throw new Error(data.detail || "Не удалось выполнить запрос");
  }
  return data;
}

async function createGuest() {
  const username = `guest_${crypto.randomUUID().slice(0, 10)}`;
  const password = `G${crypto.randomUUID()}a1`;
  await request("/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, password })
  }, false);

  const result = await request("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password })
  }, false);

  token = result.access_token;
  localStorage.setItem("support_token", token);
}

function scrollToBottom() {
  messages.scrollTop = messages.scrollHeight;
}

function formatTime(value) {
  if (!value) return new Intl.DateTimeFormat("ru-RU", {
    hour: "2-digit", minute: "2-digit"
  }).format(new Date());

  const date = new Date(value);
  return new Intl.DateTimeFormat("ru-RU", {
    hour: "2-digit", minute: "2-digit"
  }).format(date);
}

function addMessage(text, isUser, createdAt = null) {
  const row = document.createElement("article");
  row.className = `message ${isUser ? "user-message" : "bot-message"}`;

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = isUser ? "Вы" : "✦";

  const content = document.createElement("div");
  content.className = "message-content";

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  const time = document.createElement("time");
  time.className = "message-time";
  time.textContent = formatTime(createdAt);

  content.append(bubble, time);
  row.append(avatar, content);
  messages.appendChild(row);
  scrollToBottom();
}

function showWelcome() {
  messages.innerHTML = '<div class="date-divider"><span>НАЧАЛО ДИАЛОГА</span></div>';
  messages.appendChild(welcomeCard);
  welcomeCard.hidden = false;
}

async function loadHistory() {
  const history = await request(`/chat/history/${sessionId}`);
  messages.innerHTML = '<div class="date-divider"><span>ИСТОРИЯ ДИАЛОГА</span></div>';

  if (!history.length) {
    messages.appendChild(welcomeCard);
    welcomeCard.hidden = false;
    return;
  }

  welcomeCard.hidden = true;
  history.forEach(item => addMessage(item.text, item.sender === "user", item.created_at));
}

async function prepareChat() {
  try {
    if (!token) {
      await createGuest();
    }

    if (!sessionId) {
      const result = await request("/chat/session", { method: "POST" });
      sessionId = result.session_id;
      localStorage.setItem("support_session", sessionId);
      showWelcome();
    } else {
      await loadHistory();
    }
  } catch (error) {
    showToast(`Ошибка подключения: ${error.message}`);
  }
}

async function sendMessage(text) {
  if (!text || busy) return;
  if (!token || !sessionId) {
    showToast("Чат ещё подключается. Попробуйте чуть позже.");
    return;
  }

  busy = true;
  input.disabled = true;
  sendButton.disabled = true;
  welcomeCard.hidden = true;
  if (welcomeCard.parentElement === messages) welcomeCard.remove();
  addMessage(text, true);
  input.value = "";
  typing.classList.add("active");

  try {
    const result = await request("/chat/message", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, text })
    });
    await new Promise(resolve => setTimeout(resolve, 350));
    addMessage(result.answer, false);
  } catch (error) {
    addMessage(`Не удалось отправить сообщение: ${error.message}`, false);
  } finally {
    typing.classList.remove("active");
    busy = false;
    input.disabled = false;
    sendButton.disabled = false;
    input.focus();
  }
}

document.getElementById("chat-form").addEventListener("submit", event => {
  event.preventDefault();
  sendMessage(input.value.trim());
});

clearButton.addEventListener("click", async () => {
  if (!token || !sessionId || busy) return;
  try {
    await request(`/chat/history/${sessionId}`, { method: "DELETE" });
    showWelcome();
    showToast("История диалога очищена");
  } catch (error) {
    showToast(error.message);
  }
});

newChatButton.addEventListener("click", async () => {
  if (busy) return;
  try {
    const result = await request("/chat/session", { method: "POST" });
    sessionId = result.session_id;
    localStorage.setItem("support_session", sessionId);
    showWelcome();
    showToast("Создан новый диалог");
  } catch (error) {
    showToast(error.message);
  }
});

document.querySelectorAll(".suggestion").forEach(button => {
  button.addEventListener("click", () => sendMessage(button.dataset.message));
});

input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    document.getElementById("chat-form").requestSubmit();
  }
});

prepareChat();
