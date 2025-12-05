import json, os
try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.cluster import KMeans
    SKLEARN_AVAILABLE = True
except Exception:
    SKLEARN_AVAILABLE = False

CLUSTER_TO_ROLES = {
    0: "Data Scientist",
    1: "Backend Engineer",
    2: "Frontend Engineer",
    3: "Embedded Engineer",
    4: "Project Manager"
}

ROLE_SKILLS = {
    "Data Scientist": ["python","machine learning","pandas","sql","statistics","tensorflow"],
    "Backend Engineer": ["java","spring","sql","microservices","aws"],
    "Frontend Engineer": ["javascript","react","css","html","typescript"],
    "Embedded Engineer": ["c++","embedded","microcontroller","rtos"],
    "Project Manager": ["project management","leadership","communication"]
}

def cluster_profiles(texts):
    # simple fallback: classify by keywords
    labels = []
    for t in texts:
        tt = (t or "").lower()
        if "python" in tt or "pandas" in tt:
            labels.append(0)
        elif "spring" in tt or "java" in tt:
            labels.append(1)
        elif "react" in tt or "javascript" in tt:
            labels.append(2)
        elif "microcontroller" in tt or "embedded" in tt:
            labels.append(3)
        elif "manager" in tt or "lead" in tt:
            labels.append(4)
        else:
            labels.append(0)
    return labels

def predict_next_role(cluster_label):
    try:
        cl = int(cluster_label)
    except Exception:
        cl = 0
    return CLUSTER_TO_ROLES.get(cl, "Professional")

def recommend_courses(hard_skills):
    # return simple mapping of skill -> course link
    M = {
        'python': [{'course':'Python for Everybody','link':'https://www.coursera.org/specializations/python'}],
        'machine learning': [{'course':'Machine Learning (Andrew Ng)','link':'https://www.coursera.org/learn/machine-learning'}],
        'sql': [{'course':'SQL for Data Science','link':'https://www.coursera.org/learn/sql-data-science'}],
        'tensorflow':[{'course':'Deep Learning Specialization','link':'https://www.coursera.org/specializations/deep-learning'}],
        'react':[{'course':'React - The Complete Guide','link':'https://www.udemy.com/topic/react/'}],
        'java':[{'course':'Java Programming','link':'https://www.coursera.org/specializations/java-programming'}],
    }
    skills = [s.lower() for s in (hard_skills or [])]
    out = []
    for s in skills:
        if s in M:
            out.extend(M[s])
    if not out:
        out.append({'course':'Intro to Programming','link':'https://www.youtube.com/results?search_query=intro+to+programming'})
    return out

def compute_credibility_score(hard_skills):
    base = 20
    bonus = min(60, len(hard_skills)*10)
    return {"score": base+bonus, "max":100, "details": f"{len(hard_skills)} hard skills matched"}
