const listView = document.getElementById("listView");
const digestView = document.getElementById("digestView");
const messageList = document.getElementById("messageList");
const digestList = document.getElementById("digestList");
const errorBanner = document.getElementById("errorBanner");

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

function showError(msg) {
  errorBanner.textContent = msg;
  errorBanner.classList.remove("hidden");
}

function clearError() {
  errorBanner.classList.add("hidden");
}

async function apiFetch(url, options) {
  const res = await fetch(url, options);
  if (res.status === 401) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.error || "Not signed in. Run `python auth_login.py` in the terminal, then refresh.");
  }
  if (!res.ok) {
    throw new Error(`Request failed: ${res.status}`);
  }
  return res.status === 204 ? null : res.json();
}

function formatTime(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString();
}

function renderMessages(messages) {
  messageList.innerHTML = "";
  if (messages.length === 0) {
    messageList.innerHTML = "<li>No messages.</li>";
    return;
  }
  for (const m of messages) {
    const li = document.createElement("li");
    li.className = "msg" + (m.isRead ? "" : " unread");
    const from = (m.from && m.from.emailAddress) || {};
    li.innerHTML = `
      <div class="msg-top">
        <span class="msg-from">${escapeHtml(from.name || from.address || "Unknown")}</span>
        <span class="msg-time">${escapeHtml(formatTime(m.receivedDateTime))}</span>
      </div>
      <div class="msg-subject">${escapeHtml(m.subject || "(no subject)")}</div>
      <div class="msg-preview">${escapeHtml(m.bodyPreview || "")}</div>
      <div class="msg-actions">
        <button data-action="toggleRead">${m.isRead ? "Mark unread" : "Mark read"}</button>
        <button data-action="flag">Flag</button>
        <button data-action="archive">Archive</button>
        <button data-action="reply">Reply</button>
        <button data-action="delete">Delete</button>
      </div>
    `;
    li.querySelector('[data-action="toggleRead"]').addEventListener("click", () => toggleRead(m.id, !m.isRead));
    li.querySelector('[data-action="flag"]').addEventListener("click", () => flagMessage(m.id));
    li.querySelector('[data-action="archive"]').addEventListener("click", () => archiveMessage(m.id));
    li.querySelector('[data-action="reply"]').addEventListener("click", () => openReply(m.id));
    li.querySelector('[data-action="delete"]').addEventListener("click", () => deleteMessage(m.id));
    messageList.appendChild(li);
  }
}

function renderDigest(groups) {
  digestList.innerHTML = "";
  if (groups.length === 0) {
    digestList.innerHTML = "<p>No unread messages. Inbox zero!</p>";
    return;
  }
  for (const g of groups) {
    const div = document.createElement("div");
    div.className = "digest-group";
    const subjects = g.messages.map(m => `<li>${escapeHtml(m.subject || "(no subject)")}</li>`).join("");
    div.innerHTML = `<strong>${escapeHtml(g.sender)}</strong> — ${g.count} unread<ul>${subjects}</ul>`;
    digestList.appendChild(div);
  }
}

async function loadMessages() {
  clearError();
  const search = document.getElementById("search").value.trim();
  const unreadOnly = document.getElementById("unreadOnly").checked;
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (unreadOnly) params.set("unread_only", "true");
  try {
    const messages = await apiFetch(`/api/messages?${params.toString()}`);
    renderMessages(messages);
  } catch (e) {
    showError(e.message);
  }
}

async function loadDigest() {
  clearError();
  try {
    const groups = await apiFetch("/api/digest");
    renderDigest(groups);
  } catch (e) {
    showError(e.message);
  }
}

async function toggleRead(id, isRead) {
  try {
    await apiFetch(`/api/messages/${id}/read`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ isRead }),
    });
    loadMessages();
  } catch (e) { showError(e.message); }
}

async function flagMessage(id) {
  try {
    await apiFetch(`/api/messages/${id}/flag`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ flagged: true }),
    });
    loadMessages();
  } catch (e) { showError(e.message); }
}

async function archiveMessage(id) {
  try {
    await apiFetch(`/api/messages/${id}/archive`, { method: "POST" });
    loadMessages();
  } catch (e) { showError(e.message); }
}

async function deleteMessage(id) {
  if (!confirm("Delete this message?")) return;
  try {
    await apiFetch(`/api/messages/${id}`, { method: "DELETE" });
    loadMessages();
  } catch (e) { showError(e.message); }
}

function openReply(id) {
  const dialog = document.getElementById("replyDialog");
  dialog.querySelector('[name="messageId"]').value = id;
  dialog.querySelector('[name="comment"]').value = "";
  dialog.showModal();
}

document.getElementById("cancelReply").addEventListener("click", () => {
  document.getElementById("replyDialog").close();
});

document.getElementById("replyForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const id = form.messageId.value;
  const comment = form.comment.value;
  try {
    await apiFetch(`/api/messages/${id}/reply`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ comment }),
    });
    document.getElementById("replyDialog").close();
    loadMessages();
  } catch (e) { showError(e.message); }
});

document.getElementById("composeBtn").addEventListener("click", () => {
  document.getElementById("composeForm").reset();
  document.getElementById("composeDialog").showModal();
});

document.getElementById("cancelCompose").addEventListener("click", () => {
  document.getElementById("composeDialog").close();
});

document.getElementById("composeForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  try {
    await apiFetch("/api/send", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ to: form.to.value, subject: form.subject.value, body: form.body.value }),
    });
    document.getElementById("composeDialog").close();
  } catch (e) { showError(e.message); }
});

document.getElementById("refreshBtn").addEventListener("click", loadMessages);
document.getElementById("search").addEventListener("keydown", (e) => { if (e.key === "Enter") loadMessages(); });
document.getElementById("unreadOnly").addEventListener("change", loadMessages);

document.getElementById("digestBtn").addEventListener("click", () => {
  const showingDigest = !digestView.classList.contains("hidden");
  if (showingDigest) {
    digestView.classList.add("hidden");
    listView.classList.remove("hidden");
    document.getElementById("digestBtn").textContent = "Digest view";
    loadMessages();
  } else {
    listView.classList.add("hidden");
    digestView.classList.remove("hidden");
    document.getElementById("digestBtn").textContent = "List view";
    loadDigest();
  }
});

loadMessages();
