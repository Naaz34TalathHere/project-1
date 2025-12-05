import os, json, traceback
from flask import Flask, request, jsonify, render_template, send_from_directory, session, redirect, url_for, flash
from parser_file import extract_text_from_file_or_text
from nlp_skill_extractor import extract_skills_from_text
from ml_utils import cluster_profiles, predict_next_role, recommend_courses, compute_credibility_score
from course_api import search_coursera_courses, recommend_curated_courses_from_skills
from career_predictor import (
    predict_next_role_lstm,
    train_lstm_model_if_needed,
    predict_roles_from_skills,
    train_role_classifier_if_needed,
    predict_role_ml_from_text
)
from ats_score import compute_ats_score
import users as userdb
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import openai


app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.environ.get("FLASK_SECRET", "devsecret")

openai.api_key = os.environ.get("OPENAI_API_KEY")


# -------------------------------
# TRAIN MODELS ON STARTUP
# -------------------------------
try:
    _clf = train_role_classifier_if_needed()
except:
    _clf = None

try:
    train_lstm_model_if_needed()
except:
    pass


# -------------------------------
# LOGIN REQUIRED DECORATOR
# -------------------------------
def require_login(func):
    from functools import wraps
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login", next=request.path))
        return func(*args, **kwargs)
    return wrapper


# -------------------------------
# AUTH ROUTES
# -------------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()

    if not username or not password:
        flash("Username and password required.")
        return redirect(url_for("signup"))

    ok, msg = userdb.create_user(username, password)
    if not ok:
        flash("User already exists.")
        return redirect(url_for("signup"))

    flash("Signup successful. Please login.")
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()

    if userdb.verify_user(username, password):
        session["user"] = username
        flash("Logged in successfully.")
        nextp = request.args.get("next") or url_for("dashboard")
        return redirect(nextp)

    flash("Invalid credentials")
    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out")
    return redirect(url_for("index"))


# -------------------------------
# PAGES
# -------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard")
@require_login
def dashboard():
    return render_template("dashboard.html")


@app.route("/upload_resume")
@require_login
def upload_resume():
    return render_template("upload.html")


# -------------------------------
# CORE ANALYSIS ROUTE
# -------------------------------
@app.route("/analyze", methods=["POST"])
@require_login
def analyze():
    try:
        text = request.form.get("resume_text", "").strip()

        # File upload
        if "resume_file" in request.files and request.files["resume_file"].filename != "":
            f = request.files["resume_file"]
            content = f.read()
            text = extract_text_from_file_or_text(content, f.filename)

        if not text:
            return jsonify({"error": "No resume text provided"}), 400

        jd_text = request.form.get("jd_text", "").strip()

        # -------------------------------
        # SKILL EXTRACTION
        # -------------------------------
        skills = extract_skills_from_text(text) or {}
        hard_sk = skills.get("hard_skills", []) or []
        soft_sk = skills.get("soft_skills", []) or []
        inferred = skills.get("inferred_titles", []) or []

        # -------------------------------
        # CREDIBILITY SCORE
        # -------------------------------
        try:
            credibility = compute_credibility_score(hard_sk)
        except:
            credibility = {"score": 0, "max": 100}

        # -------------------------------
        # CLUSTER ROLE PREDICTION
        # -------------------------------
        try:
            cluster_label = cluster_profiles([text])[0]
        except:
            cluster_label = 0

        try:
            predicted_role = predict_next_role(cluster_label)
        except:
            predicted_role = None

        # -------------------------------
        # LSTM ROLE PREDICTION
        # -------------------------------
        try:
            lstm_prediction = predict_next_role_lstm(text)
        except:
            lstm_prediction = None

        # -------------------------------
        # ML ROLE PREDICTION
        # -------------------------------
        try:
            role_predictions = predict_roles_from_skills(
                hard_sk + soft_sk + inferred, top_k=6
            )
        except:
            role_predictions = []

        predicted_role_from_resume = (
            role_predictions[0]["role"] if role_predictions else None
        )

        try:
            ml_preds = predict_role_ml_from_text(text, top_k=3)
        except:
            ml_preds = []

        # -------------------------------
        # COURSE RECOMMENDATIONS
        # -------------------------------
        try:
            courses_static = recommend_courses(hard_sk)
        except:
            courses_static = []

        # Live course search
        try:
            query = " ".join(hard_sk) or " ".join(inferred)
            dynamic_courses = search_coursera_courses(query) if query else []
        except:
            dynamic_courses = []

        # Curated courses
        try:
            skills_for_courses = hard_sk + soft_sk + inferred
            curated_courses = recommend_curated_courses_from_skills(skills_for_courses)
        except:
            curated_courses = []

        # -------------------------------
        # ATS SCORE
        # -------------------------------
        try:
            ats_result = compute_ats_score(text, jd_text)
            ats_matched = ats_result.get("matched", [])
            ats_missing = ats_result.get("missing", [])
        except:
            ats_result = {}
            ats_matched = []
            ats_missing = []

        # -------------------------------
        # JD SKILL MATCHING
        # -------------------------------
        try:
            jd_skills = extract_skills_from_text(jd_text).get("hard_skills", []) if jd_text else []
            resume_flat = list(set([s.lower() for s in (hard_sk + soft_sk + inferred)]))

            matched_skills = sorted([s for s in resume_flat if s in [j.lower() for j in jd_skills]])
            missing_skills = sorted([j.lower() for j in jd_skills if j.lower() not in resume_flat])
        except:
            matched_skills = ats_matched
            missing_skills = ats_missing

        # -------------------------------
        # FINAL RESULT OBJECT
        # -------------------------------
        result = {
            "skills": skills,
            "credibility": credibility,
            "career_profile_cluster": cluster_label,
            "predicted_role": predicted_role,
            "predicted_role_from_resume": predicted_role_from_resume,
            "predicted_role_ml": ml_preds,
            "predicted_next_role_lstm": lstm_prediction,
            "predicted_roles_from_skills": role_predictions,
            "recommended_courses_static": courses_static,
            "recommended_courses_live": dynamic_courses,
            "recommended_courses_curated": curated_courses,
            "ats_score": ats_result,
            "ats_matched": ats_matched,
            "ats_missing": ats_missing,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "resume_text": text
        }

        # Normalize credibility 0–1
        try:
            sc = credibility.get("score", 0)
            mx = credibility.get("max", 100)
            result["credibility_normalized"] = float(sc) / float(mx) if mx else 0
        except:
            result["credibility_normalized"] = 0

        session["last_analysis"] = result

        if request.form.get("_webflow") == "1":
            return redirect(url_for("ats_step"))

        return jsonify(result), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": "Internal error", "details": str(e)}), 500


# -------------------------------
# API ROUTES
# -------------------------------
@app.route("/api/last_analysis")
@require_login
def api_last():
    return jsonify(session.get("last_analysis") or {}), 200


@app.route("/ats_step")
@require_login
def ats_step():
    return render_template("ats.html", analysis=session.get("last_analysis", {}))


@app.route("/prediction_step")
@require_login
def prediction_step():
    return render_template("prediction.html", analysis=session.get("last_analysis", {}))


@app.route("/courses_step")
@require_login
def courses_step():
    return render_template("courses.html", analysis=session.get("last_analysis", {}))


from flask import request, jsonify

# -------------------------------
# CHATBOT ROUTE
# -------------------------------
@app.route("/chat", methods=["POST"])
def chat():
    try:
        query = request.form.get("query", "").strip()
        resume_text = request.form.get("resume_text", "").strip()  # may be used for context later

        if not query:
            return jsonify({"error": "No query provided"}), 400

        # Debug log: print query received
        print(f"Chat query received: {query}")

        # Call OpenAI ChatCompletion API for advanced chatbot response
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant for resume and interview preparation."},
                    {"role": "user", "content": query}
                ],
                max_tokens=200,
                n=1,
                stop=None,
                temperature=0.7,
            )
            answer = response.choices[0].message['content'].strip()

            print(f"Chatbot answer: {answer}")

            if not answer:
                return jsonify({"error": "No answer returned from OpenAI."}), 500

            return jsonify({"answer": answer}), 200

        except Exception as oe:
            print(f"OpenAI API call error: {oe}")
            return jsonify({"error": "OpenAI API call failed", "message": str(oe)}), 500

    except Exception as e:
        print(f"Internal chat handler error: {e}")
        return jsonify({"error": "Internal error", "message": str(e)}), 500

# -------------------------------
# RUN APP
# -------------------------------
@app.route("/chatbot")
@require_login
def chatbot_page():
    return render_template("chatbot.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

