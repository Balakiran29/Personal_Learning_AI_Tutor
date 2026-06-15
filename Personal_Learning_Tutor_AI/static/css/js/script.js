async function uploadPDF() {
    const file = document.getElementById("pdfUpload").files[0];

    if (!file) {
        alert("Select a PDF first");
        return;
    }

    const formData = new FormData();
    formData.append("pdf", file);

    const res = await fetch("/upload", {
        method: "POST",
        body: formData
    });

    const data = await res.json();

    alert(data.message || data.error);
}


async function askQuestion() {
    const q = document.getElementById("question").value;

    const res = await fetch("/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ question: q })
    });

    const data = await res.json();

    addMessage(q, "user");
    addMessage(data.answer, "bot");
}


async function getSummary() {
    const res = await fetch("/summary");

    const data = await res.json();

    addMessage(data.summary, "bot");
}


function addMessage(text, type) {
    const chatbox = document.getElementById("chatbox");

    const msg = document.createElement("div");
    msg.className = `message ${type}`;
    msg.innerText = text;

    chatbox.appendChild(msg);

    chatbox.scrollTop = chatbox.scrollHeight;
}