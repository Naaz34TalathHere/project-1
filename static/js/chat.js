document.addEventListener("DOMContentLoaded", function () {
  const chatContainer = document.getElementById("chat-container");
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");

  function appendMessage(sender, message) {
    const messageElem = document.createElement("div");
    messageElem.className = sender === "user" ? "chat-message user" : "chat-message bot";
    messageElem.style.padding = "6px 10px";
    messageElem.style.marginBottom = "8px";
    messageElem.style.borderRadius = "5px";
    if (sender === "user") {
      messageElem.style.backgroundColor = "#cce5ff";
      messageElem.style.textAlign = "right";
    } else {
      messageElem.style.backgroundColor = "#e2e3e5";
      messageElem.style.textAlign = "left";
    }
    messageElem.textContent = message;
    chatContainer.appendChild(messageElem);
    chatContainer.scrollTop = chatContainer.scrollHeight;
  }

  async function sendQuery(query) {
    try {
      const formData = new FormData();
      formData.append("query", query);

      const response = await fetch("/chat", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json();
        appendMessage("bot", `Error: ${errData.error || "Unknown error"}`);
        return;
      }

      const data = await response.json();
      appendMessage("bot", data.answer || "No answer provided.");
    } catch (error) {
      appendMessage("bot", `Error: ${error.message}`);
    }
  }

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const query = chatInput.value.trim();
    if (!query) return;
    appendMessage("user", query);
    chatInput.value = "";
    sendQuery(query);
  });
});
