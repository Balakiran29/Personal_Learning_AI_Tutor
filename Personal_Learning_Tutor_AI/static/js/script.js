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

    if (data.filename) {
        updateUploadState(true, data.filename);
    }
}


async function askQuestion() {
    const questionInput = document.getElementById("question");
    const q = questionInput.value.trim();

    if (!q) {
        return;
    }

    const res = await fetch("/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ question: q })
    });

    const data = await res.json();
    addMessage(q, "user");
    if (data.error) {
        addMessage(data.error, "bot");
    } else {
        addMessage(data.answer, "bot");
    }

    questionInput.value = "";
}


async function getSummary() {
    const res = await fetch("/summary");

    const data = await res.json();
    if (data.error) {
        addMessage(data.error, "bot");
    } else {
        addMessage(data.summary, "bot");
    }
}

async function deletePDF() {
    const confirmed = confirm("Are you sure you want to delete the uploaded PDF?");
    if (!confirmed) {
        return;
    }

    const res = await fetch("/delete_pdf", {
        method: "POST"
    });

    const data = await res.json();
    alert(data.message || data.error);

    if (!data.error) {
        updateUploadState(false, null);
    }
}

async function loadStatus() {
    const res = await fetch("/status");
    const data = await res.json();

    updateUploadState(data.pdf_loaded, data.filename);
}

function updateUploadState(isLoaded, filename) {
    const uploadedPdf = document.getElementById("uploadedPdf");
    const deleteButton = document.getElementById("deletePdfBtn");

    if (isLoaded && filename) {
        uploadedPdf.textContent = `Uploaded: ${filename}`;
        deleteButton.disabled = false;
    } else {
        uploadedPdf.textContent = "No PDF uploaded";
        deleteButton.disabled = true;
    }
}

async function getQuiz() {
    const res = await fetch("/quiz");
    const data = await res.json();

    if (data.error) {
        addMessage(data.error, "bot");
        return;
    }

    if (!data.quiz || data.quiz.length === 0) {
        addMessage("No quiz questions could be generated from this PDF.", "bot");
        return;
    }

    data.quiz.forEach((item, index) => {
        addMessage(`Quiz ${index + 1}: ${item.question}`, "bot");
        addMessage(`Answer ${index + 1}: ${item.answer}`, "bot");
    });
}

function addMessage(text, type) {
    const chatbox = document.getElementById("chatbox");

    const msg = document.createElement("div");
    msg.className = `message ${type}`;
    msg.innerText = text;

    chatbox.appendChild(msg);

    chatbox.scrollTop = chatbox.scrollHeight;
}

window.addEventListener("load", loadStatus);
