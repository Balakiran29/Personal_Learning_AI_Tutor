from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
import os
from utils.pdf_processor import process_pdf
from utils.chatbot import ask_question, summarize_docs, generate_quiz
from utils.embeddings import clear_index

load_dotenv()

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

pdf_loaded = False
current_pdf = None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    global pdf_loaded, current_pdf

    try:
        file = request.files["pdf"]

        filepath = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filepath)

        process_pdf(filepath)

        pdf_loaded = True
        current_pdf = file.filename

        return jsonify({"message": "PDF uploaded successfully", "filename": file.filename})

    except Exception as e:
        return jsonify({"error": str(e)})


@app.route("/chat", methods=["POST"])
def chat():
    global pdf_loaded

    if not pdf_loaded:
        return jsonify({"answer": "Please upload a PDF first."})

    data = request.get_json()
    question = data["question"]

    try:
        answer = ask_question(question)
        return jsonify({"answer": answer})
    except Exception as e:
        return jsonify({"error": str(e)}), 200


@app.route("/summary")
def summary():
    global pdf_loaded

    if not pdf_loaded:
        return jsonify({"summary": "Upload a PDF first."})

    try:
        return jsonify({"summary": summarize_docs()})
    except Exception as e:
        return jsonify({"error": str(e)}), 200


@app.route("/quiz")
def quiz():
    global pdf_loaded

    if not pdf_loaded:
        return jsonify({"quiz": [], "error": "Upload a PDF first."}), 200

    try:
        quiz_data = generate_quiz()
        if not quiz_data:
            return jsonify({"quiz": [], "error": "Unable to generate quiz from the uploaded PDF."}), 200
        return jsonify({"quiz": quiz_data})
    except Exception as e:
        return jsonify({"quiz": [], "error": str(e)}), 200


@app.route("/delete_pdf", methods=["POST"])
def delete_pdf():
    global pdf_loaded, current_pdf

    if not current_pdf:
        return jsonify({"error": "No uploaded PDF to delete."}), 200

    try:
        filepath = os.path.join(UPLOAD_FOLDER, current_pdf)
        if os.path.exists(filepath):
            os.remove(filepath)

        clear_index()
        pdf_loaded = False
        current_pdf = None

        return jsonify({"message": "Uploaded PDF deleted."})
    except Exception as e:
        return jsonify({"error": str(e)}), 200


@app.route("/status")
def status():
    return jsonify({"pdf_loaded": pdf_loaded, "filename": current_pdf})


if __name__ == "__main__":
    app.run(debug=True)