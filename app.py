import os
import uuid

from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv

from rag.parser import extract_text
from rag.chunker import chunk_text
from rag.vector_store import add_chunks, list_documents, clear
from rag.qa import answer_question

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "docx", "doc", "txt", "md"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    ai_available = bool(os.environ.get("ANTHROPIC_API_KEY"))
    return render_template("index.html", ai_available=ai_available, documents=list_documents())


@app.route("/api/documents", methods=["GET"])
def get_documents():
    return jsonify({"documents": list_documents()})


@app.route("/api/upload", methods=["POST"])
def upload():
    if "document" not in request.files:
        return jsonify({"error": "No document uploaded."}), 400

    file = request.files["document"]
    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type. Please upload a PDF, DOCX, TXT, or MD file."}), 400

    temp_name = f"{uuid.uuid4().hex}_{file.filename}"
    temp_path = os.path.join(app.config["UPLOAD_FOLDER"], temp_name)
    file.save(temp_path)

    try:
        text = extract_text(temp_path)
        if not text.strip():
            return jsonify({"error": "Could not extract any text from that file."}), 400

        chunks = chunk_text(text)
        if not chunks:
            return jsonify({"error": "That file didn't produce any usable text chunks."}), 400

        doc_id = uuid.uuid4().hex
        add_chunks(chunks, source=file.filename, doc_id=doc_id)

        return jsonify({
            "message": f"Added '{file.filename}' ({len(chunks)} chunks).",
            "documents": list_documents(),
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.route("/api/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Please provide a question."}), 400

    result = answer_question(question)
    return jsonify(result)


@app.route("/api/clear", methods=["POST"])
def clear_library():
    clear()
    return jsonify({"message": "Library cleared.", "documents": []})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
