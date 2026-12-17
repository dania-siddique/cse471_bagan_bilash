// Live chat (Dania). Used by both chat/user.html and chat/admin.html.
// The server knows who we are from the login cookie, so we only send text
// (and, for admins, which conversation to reply to).
(function () {
  const box = document.getElementById("chat-box");
  if (!box) return;
  const isAdmin = box.dataset.me === "admin";
  const conversation = box.dataset.conversation ? Number(box.dataset.conversation) : null;
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const status = document.getElementById("chat-status");

  // ws:// on http, wss:// on https.
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${scheme}://${location.host}/ws/chat`);

  socket.onopen = () => { if (status) status.textContent = "Connected"; };
  socket.onclose = () => { if (status) status.textContent = "Disconnected. Refresh the page to reconnect."; };

  // Build the bubble with textContent (never innerHTML), so a message like
  // "<script>…" shows as text instead of running. The old code used innerHTML.
  function addMessage(msg) {
    box.querySelector(".empty")?.remove();
    const mine = msg.from_admin === isAdmin;
    const div = document.createElement("div");
    div.className = "msg " + (mine ? "mine" : "theirs");
    const who = document.createElement("b");
    who.textContent = mine && !isAdmin ? "You" : msg.sender;
    const time = document.createElement("span");
    time.className = "time";
    time.textContent = " " + msg.time;
    const text = document.createElement("div");
    text.textContent = msg.text;
    div.append(who, time, text);
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
  }

  socket.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (isAdmin && msg.conversation !== conversation) {
      // A message in another conversation: tell the admin.
      if (status) status.textContent = `New message from ${msg.sender}. Refresh the inbox to see it.`;
      return;
    }
    addMessage(msg);
  };

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || socket.readyState !== WebSocket.OPEN) return;
    socket.send(JSON.stringify(isAdmin ? { text, to: conversation } : { text }));
    input.value = "";
  });

  box.scrollTop = box.scrollHeight;
})();
