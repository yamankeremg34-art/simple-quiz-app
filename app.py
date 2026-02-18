import os
from flask import Flask, render_template, request, redirect, url_for, session
from pymongo import MongoClient
from dotenv import load_dotenv

# 1. Localde çalışıyorsak .env dosyasını yükle
# Azure'da bu dosya olmayacak ama Azure kendi ayarlarını otomatik verecek.
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "default_secret")

# 2. Veritabanı Bağlantısı (Hard Requirement: Env Vars)
# Şifreyi asla buraya açık yazmıyoruz!
MONGO_URI = os.environ.get("MONGO_URI")
DB_NAME = os.environ.get("DB_NAME", "QuizDB")

if not MONGO_URI:
    raise ValueError("No MONGO_URI found in environment variables")

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
questions_collection = db["questions"]

# --- Rotalar (Routes) ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/add', methods=['GET', 'POST'])
def add_question():
    if request.method == 'POST':
        # Formdan gelen veriyi al
        question_text = request.form.get('question')
        option_a = request.form.get('option_a')
        option_b = request.form.get('option_b')
        option_c = request.form.get('option_c')
        option_d = request.form.get('option_d')
        correct_answer = request.form.get('correct_answer') # 'A', 'B', 'C', 'D'

        # MongoDB'ye JSON (Dictionary) olarak kaydet
        new_question = {
            "text": question_text,
            "options": {
                "A": option_a,
                "B": option_b,
                "C": option_c,
                "D": option_d
            },
            "correct": correct_answer
        }
        questions_collection.insert_one(new_question)
        return redirect(url_for('index'))
    
    return render_template('add_question.html')

@app.route('/quiz', methods=['GET', 'POST'])
def quiz():
    if request.method == 'POST':
        # Kullanıcı cevaplarını gönderdi, puanı hesapla
        score = 0
        total = 0
        # Form verisi: {'question_id': 'selected_option', ...}
        for key, value in request.form.items():
            # MongoDB'den soruyu bul (ID'ye göre değil text'e göre basit yapalım şimdilik)
            # Not: Gerçek projede ID kullanmak daha doğrudur ama bu basit örnek.
            question = questions_collection.find_one({"text": key})
            if question:
                total += 1
                if question["correct"] == value:
                    score += 1
        
        return render_template('result.html', score=score, total=total)

    # GET isteği: Rastgele 5 soru getir (MongoDB Aggregation)
    pipeline = [{"$sample": {"size": 5}}]
    quiz_questions = list(questions_collection.aggregate(pipeline))
    
    return render_template('quiz.html', questions=quiz_questions)

if __name__ == '__main__':
    app.run(debug=True)