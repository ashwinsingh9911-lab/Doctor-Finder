function toggleChat() {
    const box = document.getElementById("chat-box");
    box.style.display = box.style.display === "none" ? "" : "none";
}
function sendChat() {
    const input = document.getElementById("chat-input");
    const log = document.getElementById("chat-log");
    const message = input.value;
    if (!message) return;
    log.innerHTML += "<div>User: " + message + "</div>";
    input.value = "";
    fetch("/ai_chat", {
        method: "POST",
        body: JSON.stringify({message}),
        headers: {"Content-Type": "application/json"}
    })
    .then(res => res.json())
    .then(data => {
        log.innerHTML += "<div>AI: " + data.bot + "</div>";
        log.scrollTop = log.scrollHeight;
    });
}
