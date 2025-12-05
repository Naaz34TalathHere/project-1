import re
from nlp_skill_extractor import HARD_SKILLS, SOFT_SKILLS, extract_skills_from_text

def _extract_keywords_from_text(text):
    txt = (text or "").lower()
    kws = set()
    for s in HARD_SKILLS + SOFT_SKILLS:
        if re.search(r"\b" + re.escape(s) + r"\b", txt):
            kws.add(s.lower())
    # also capture common bigrams like 'machine learning'
    if 'machine learning' in txt:
        kws.add('machine learning')
    if 'deep learning' in txt:
        kws.add('deep learning')
    return sorted(list(kws))

def compute_ats_score(resume_text, jd_text):
    """Return a dict: {'score':int, 'matched':[], 'missing':[], 'details':str}"""
    try:
        resume_skills = extract_skills_from_text(resume_text).get('hard_skills', []) if resume_text else []
        resume_skills = [s.lower() for s in resume_skills]
    except Exception:
        resume_skills = _extract_keywords_from_text(resume_text)

    job_skills = _extract_keywords_from_text(jd_text) if jd_text else []
    # If no job_skills provided, try to infer a target role and use common skills heuristics (fallback)
    if not job_skills:
        # fallback: use resume_skills as job_skills for a lenient comparison
        job_skills = resume_skills[:5]

    matched = sorted(list(set(resume_skills).intersection(set(job_skills))))
    missing = sorted([s for s in job_skills if s not in matched])

    if job_skills:
        score = int(round((len(matched) / float(len(job_skills))) * 100))
    else:
        score = 0
    # ensure reasonable lower bound: if some matched skills present, but score 0, bump to 20
    if matched and score < 20:
        score = max(20, score)

    details = f"{len(matched)} of {len(job_skills)} job skills matched"
    return {'score': score, 'matched': matched, 'missing': missing, 'details': details}
