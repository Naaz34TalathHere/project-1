#!/usr/bin/env python3
import json, sys
from nlp_skill_extractor import extract_skills_from_text
from ats_score import compute_ats_score
from ml_utils import cluster_profiles, predict_next_role, recommend_courses, compute_credibility_score
from course_api import search_coursera_courses

resume = "John Doe\nEmail: johndoe@gmail.com\nPhone: +91-9876543210\n\nProfessional Summary:\nData Analyst with 3+ years of experience in data visualization, data cleaning, and predictive analytics. Skilled in Python, SQL, Excel, Power BI, and Tableau. Strong analytical and problem-solving skills.\n\nSkills:\nPython, Pandas, NumPy, SQL, Excel, Power BI, Tableau, Data Cleaning, Data Visualization, Machine Learning, Statistics\n\nExperience:\nData Analyst \u2014 XYZ Corp (2021\u2013Present)\n- Built Power BI dashboards to track business KPIs.\n- Performed data cleaning and ETL in Python using Pandas.\n- Automated weekly reports using SQL and Excel macros.\n\nEducation:\nB.Sc. in Computer Science \u2014 Delhi University (2019)\n"
jd = "Job Title: Data Analyst\n\nResponsibilities:\n- Analyze data using Python and SQL\n- Create dashboards in Power BI and Tableau\n- Work with large datasets and perform ETL\n- Support data-driven business decisions through visualization\n\nRequired Skills:\nPython, SQL, Power BI, Tableau, Data Cleaning, Data Visualization, Machine Learning\nPreferred: Excel, Statistics, Communication Skills\n"

print("=== SAMPLE RESUME ===\n", resume[:400], "\n...\n")
skills = extract_skills_from_text(resume)
print("Extracted skills:", skills)
ats = compute_ats_score(resume, jd)
print("ATS result:", ats)
cred = compute_credibility_score(skills.get('hard_skills', []))
print("Credibility:", cred)
cluster = cluster_profiles([resume])[0]
print("Cluster label:", cluster)
pred_role = predict_next_role(cluster)
print("Predicted role:", pred_role)
courses = recommend_courses(skills.get('hard_skills', []))
print("Static courses:", courses)
try:
    live = search_coursera_courses(' '.join(skills.get('hard_skills', [])[:5]))
except Exception as e:
    live = []
    print("Live search failed:", e)
print("Live courses (sample):", live)
result = {
    "skills": skills,
    "ats": ats,
    "credibility": cred,
    "cluster": cluster,
    "predicted_role": pred_role,
    "courses_static": courses,
    "courses_live": live
}
print("\n=== FINAL RESULT JSON ===")
print(json.dumps(result, indent=2))
