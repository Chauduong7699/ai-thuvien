from flask import Flask, render_template, request, jsonify
import ollama
import os
import re
import PyPDF2

app = Flask(__name__)

DATA_FOLDER = "data"
os.makedirs(DATA_FOLDER, exist_ok=True)

documents = ""

# ==========================
# LOAD ALL PDF
# ==========================

def load_all_pdfs():

    global documents
    documents = ""

    for file in os.listdir(DATA_FOLDER):

        if file.endswith(".pdf"):

            path = os.path.join(DATA_FOLDER, file)

            try:
                with open(path, "rb") as f:

                    reader = PyPDF2.PdfReader(f)

                    for page in reader.pages:

                        text = page.extract_text()

                        if text:
                            documents += text + "\n"

            except:
                pass

    print("📚 Đã tải tài liệu")


# ==========================
# TÌM ĐIỀU LUẬT
# ==========================

def find_article(question):

    match = re.search(r"điều\s*(\d+)", question.lower())

    if match:

        number = match.group(1)

        pattern = rf"(Điều\s*{number}.*?)(?=Điều\s*\d+|$)"

        result = re.search(pattern, documents, re.DOTALL | re.IGNORECASE)

        if result:
            return result.group(1)

    return None


# ==========================
# ÉP TIẾNG VIỆT
# ==========================

def force_vietnamese(answer):

    if re.search(r"[a-zA-Z]{7,}", answer):

        retry = ollama.chat(
            model="qwen2.5:3b",
            messages=[
                {
                    "role":"system",
                    "content":"Viết lại hoàn toàn bằng tiếng Việt."
                },
                {
                    "role":"user",
                    "content":answer
                }
            ]
        )

        return retry["message"]["content"]

    return answer


# ==========================
# AI HỎI THEO TÀI LIỆU
# ==========================

def ask_ai(question):

    context = documents[:7000]

    prompt = f"""
Bạn là AI trợ lý pháp luật của hệ thống THƯ VIỆN SỐ.

QUY TẮC:
- Chỉ trả lời bằng tiếng Việt
- Không dùng tiếng Anh
- Trả lời ngắn gọn dễ hiểu
- Nếu có điều luật -> trích dẫn

TÀI LIỆU:
{context}

CÂU HỎI:
{question}

Trả lời theo format:

📜 Điều luật

🧠 Giải thích

📌 Ví dụ (nếu cần)
"""

    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[{"role":"user","content":prompt}]
    )

    answer = response["message"]["content"]

    return force_vietnamese(answer)


# ==========================
# CHAT TỰ DO
# ==========================

def free_chat(question):

    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[
            {
                "role":"system",
                "content":"""
Bạn là trợ lý AI.

Quy tắc:
- Chỉ trả lời tiếng Việt
- Không dùng tiếng Anh
- Trả lời rõ ràng
"""
            },
            {
                "role":"user",
                "content":question
            }
        ]
    )

    answer = response["message"]["content"]

    return force_vietnamese(answer)


# ==========================
# TÓM TẮT
# ==========================

def summarize():

    context = documents[:6000]

    prompt = f"""
Hãy tóm tắt tài liệu sau bằng tiếng Việt:

{context}
"""

    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[{"role":"user","content":prompt}]
    )

    return response["message"]["content"]


# ==========================
# TẠO TRẮC NGHIỆM
# ==========================

def generate_quiz():

    context = documents[:6000]

    prompt = f"""
Dựa vào tài liệu sau hãy tạo 5 câu hỏi trắc nghiệm.

{context}

Yêu cầu:
- 4 đáp án A B C D
- ghi rõ đáp án đúng
- tiếng Việt
"""

    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[{"role":"user","content":prompt}]
    )

    return response["message"]["content"]


# ==========================
# ROUTES
# ==========================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/ask", methods=["POST"])
def ask():

    question = request.json.get("question","").strip()

    if not question:
        return jsonify({"answer":"Vui lòng nhập câu hỏi."})

    # tìm điều luật

    article = find_article(question)

    if article:
        return jsonify({"answer":article})

    # tóm tắt

    if "tóm tắt" in question.lower():

        return jsonify({"answer": summarize()})

    # trắc nghiệm

    if "trắc nghiệm" in question.lower():

        return jsonify({"answer": generate_quiz()})

    # hỏi theo tài liệu

    if documents and len(question) > 5:

        return jsonify({"answer": ask_ai(question)})

    # chat

    return jsonify({"answer": free_chat(question)})


# ==========================
# UPLOAD
# ==========================

@app.route("/upload", methods=["POST"])
def upload():

    file = request.files["file"]

    if file and file.filename.endswith(".pdf"):

        path = os.path.join(DATA_FOLDER, file.filename)

        file.save(path)

        load_all_pdfs()

        return jsonify({"status":"uploaded"})

    return jsonify({"status":"invalid"})


# ==========================
# RESET
# ==========================

@app.route("/reset", methods=["POST"])
def reset():
    return jsonify({"status":"ok"})


# ==========================
# START
# ==========================

if __name__ == "__main__":

    load_all_pdfs()

    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)