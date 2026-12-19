// Live chat (Dania). Used by both chat/user.html and chat/admin.html.
// The server knows who we are from the login cookie, so we only send text
// (and, for admins, which conversation to reply to).
//
// CRUD (v3.0): new messages go over the WebSocket; editing and deleting use
// fetch() with PUT and DELETE on /api/chat/messages/{id}. The server then
// pushes {"type": "edited"} or {"type": "deleted"} to everyone in the
// conversation, so all open tabs change at the same moment.
(function () {
  const box = document.getElementById("chat-box");
  if (!box) return;
  const isAdmin = box.dataset.me === "admin";
  const conversation = box.dataset.conversation ? Number(box.dataset.conversation) : null;
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const status = document.getElementById("chat-status");
  const say = (text) => { if (status) status.textContent = text; };

  // ws:// on http, wss:// on https.
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${scheme}://${location.host}/ws/chat`);

  socket.onopen = () => say("Connected");
  socket.onclose = () => say("Disconnected. Refresh the page to reconnect.");

  // ---- Edit / Delete buttons ----
  async function send(method, id, body) {
    const res = await fetch(`/api/chat/messages/${id}`, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) say((await res.json().catch(() => ({}))).detail || "That did not work.");
  }

  function addTools(div) {
    const mine = div.dataset.mine === "1";
    if (!mine && !isAdmin) return;           // members can only touch their own messages
    const tools = document.createElement("span");
    tools.className = "tools";
    if (mine) {
      const edit = document.createElement("button");
      edit.type = "button";
      edit.textContent = "Edit";
      edit.onclick = () => {
        const current = div.querySelector(".text").textContent;
        const text = prompt("Edit your message:", current);
        if (text !== null && text.trim() && text.trim() !== current) send("PUT", div.dataset.id, { text: text.trim() });
      };
      tools.append(edit);
    }
    const del = document.createElement("button");
    del.type = "button";
    del.textContent = "Delete";
    del.onclick = () => { if (confirm("Delete this message?")) send("DELETE", div.dataset.id); };
    tools.append(del);
    div.querySelector(".time").after(tools);
  }

  // Build the bubble with textContent (never innerHTML), so a message like
  // "<script>…" shows as text instead of running. The old code used innerHTML.
  function addMessage(msg) {
    box.querySelector(".empty")?.remove();
    const mine = msg.from_admin === isAdmin;
    const div = document.createElement("div");
    div.className = "msg " + (mine ? "mine" : "theirs");
    div.dataset.id = msg.id;
    div.dataset.mine = mine ? "1" : "0";
    const who = document.createElement("b");
    who.textContent = mine && !isAdmin ? "You" : msg.sender;
    const time = document.createElement("span");
    time.className = "time";
    time.textContent = " " + msg.time;
    const text = document.createElement("div");
    text.className = "text";
    text.textContent = msg.text;
    div.append(who, " ", time, text);
    addTools(div);
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  function findMessage(id) { return box.querySelector(`.msg[data-id="${id}"]`); }

  socket.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (isAdmin && msg.conversation !== conversation) {
      // Something happened in another conversation: tell the admin.
      if (msg.type === "message") say(`New message from ${msg.sender}. Refresh the inbox to see it.`);
      return;
    }
    if (msg.type === "edited") {
      const div = findMessage(msg.id);
      if (!div) return;
      div.querySelector(".text").textContent = msg.text;
      if (!div.querySelector(".edited")) {
        const mark = document.createElement("span");
        mark.className = "edited";
        mark.textContent = " (edited)";
        div.querySelector(".text").before(mark);
      }
    } else if (msg.type === "deleted") {
      findMessage(msg.id)?.remove();
    } else {
      addMessage(msg);
    }
  };

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || socket.readyState !== WebSocket.OPEN) return;
    socket.send(JSON.stringify(isAdmin ? { text, to: conversation } : { text }));
    input.value = "";
  });

  box.querySelectorAll(".msg[data-id]").forEach(addTools);   // messages already on the page
  box.scrollTop = box.scrollHeight;
})();
