import re
HARD_SKILLS = [
    "python","java","c++","c","sql","mongodb","tensorflow","pytorch","keras","scikit-learn",
    "pandas","numpy","matplotlib","seaborn","react","javascript","html","css","nodejs",
    "aws","docker","kubernetes","linux","git","excel","tableau","power bi","powerbi","spark","hadoop",
    "rest","graphql","django","flask","spring","typescript","bash"
]
SOFT_SKILLS = [
    "communication","leadership","team","management","collaboration","problem solving",
    "presentation","time management","organizational","adaptability","creativity"
]

TITLE_KEYWORDS = [
    "engineer","developer","scientist","analyst","manager","lead","architect","intern","consultant"
]

def extract_skills_from_text(text):
    if not text:
        return {"hard_skills":[], "soft_skills":[], "inferred_titles":[], "method":"empty"}
    txt = text.lower()
    # normalize variants
    txt = txt.replace("powerbi", "power bi").replace("power-bi", "power bi")
    tokens = re.findall(r"[a-z0-9]+", txt)
    token_set = set(tokens)
    hard = set()
    soft = set()
    # check multi-word skills explicitly
    if "power bi" in txt:
        hard.add("power bi")
    if "machine learning" in txt:
        hard.add("machine learning")
    if "deep learning" in txt:
        hard.add("deep learning")
    # check single-token skills
    for s in HARD_SKILLS:
        s_clean = s.replace(" ", "")
        if " " in s:
            # multiword already handled
            continue
        if s_clean in token_set:
            hard.add(s)
    for s in SOFT_SKILLS:
        if s in token_set:
            soft.add(s)
    inferred = []
    for line in txt.splitlines():
        for tk in TITLE_KEYWORDS:
            if tk in line and len(line.split())<=8:
                clean = re.sub(r'[^a-z0-9 /\\-]', ' ', line).strip()
                if clean and clean not in inferred:
                    inferred.append(clean.title())
    if not inferred:
        for tk in TITLE_KEYWORDS:
            m = re.search(r"(\\b[a-zA-Z0-9 ]{1,40}\\b" + tk + r"\\b)", txt)
            if m:
                inferred.append(m.group(0).strip().title())
    return {"hard_skills": sorted(list(hard)), "soft_skills": sorted(list(soft)), "inferred_titles": inferred[:5], "method":"token_rules"}
