import requests
from bs4 import BeautifulSoup
def search_coursera_courses(query, max_results=5):
    if not query or len(query.strip())==0:
        return []
    try:
        q = query.replace(" ", "+")
        url = f"https://www.coursera.org/search?query={q}"
        headers = {"User-Agent":"Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code != 200:
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.find_all("a", {"data-e2e":"search-result-card"}, limit=max_results)
        results = []
        for c in cards:
            title = c.find("h2")
            title_text = title.get_text(strip=True) if title else c.get_text(strip=True)[:120]
            href = c.get("href")
            link = "https://www.coursera.org" + href if href and href.startswith("/") else href
            results.append({"title": title_text, "link": link})
        if not results:
            headings = soup.find_all(["h2","h3"], limit=max_results)
            for h in headings:
                txt = h.get_text(strip=True)
                if len(txt)>5:
                    results.append({"title": txt, "link": None})
                    if len(results)>=max_results:
                        break
        return results[:max_results]
    except Exception:
        return []

# Added curated links for course recommendations (YouTube + Coursera)
CURATED_COURSES = {
    "python": [
        {"course": "Python for Everybody (Coursera)", "link": "https://www.coursera.org/specializations/python"},
        {"course": "freeCodeCamp.org - Python Full Course (YouTube)", "link": "https://www.youtube.com/watch?v=rfscVS0vtbw"}
    ],
    "sql": [
        {"course": "SQL for Data Science (Coursera)", "link": "https://www.coursera.org/learn/sql-data-science"},
        {"course": "freeCodeCamp.org - SQL Full Course (YouTube)", "link": "https://www.youtube.com/watch?v=HXV3zeQKqGY"}
    ],
    "machine learning": [
        {"course": "Machine Learning by Andrew Ng (Coursera)", "link": "https://www.coursera.org/learn/machine-learning"},
        {"course": "freeCodeCamp.org - Machine Learning Full Course (YouTube)", "link": "https://www.youtube.com/watch?v=Gv9_4yMHFhI"}
    ],
    "excel": [
        {"course": "Excel Skills for Business (Coursera)", "link": "https://www.coursera.org/specializations/excel"},
        {"course": "Excel Tutorial for Beginners (YouTube)", "link": "https://www.youtube.com/watch?v=8lG0h3rQw8I"}
    ],
    "power bi": [
        {"course": "Getting Started with Power BI (Coursera)", "link": "https://www.coursera.org/learn/power-bi"},
        {"course": "Power BI Full Course (YouTube)", "link": "https://www.youtube.com/watch?v=AGrl-H87pRU"}
    ],
    "tableau": [
        {"course": "Data Visualization with Tableau (Coursera)", "link": "https://www.coursera.org/learn/visualization-tableau"},
        {"course": "Tableau Full Course (YouTube)", "link": "https://www.youtube.com/watch?v=9S6pG4YQ6uI"}
    ]
}

def recommend_curated_courses_from_skills(skills, top_n=5):
    """Return curated course links for skills present in the resume."""
    skills_low = [s.lower() for s in skills]
    recs = []
    for skill in skills_low:
        if skill in CURATED_COURSES:
            for c in CURATED_COURSES[skill]:
                recs.append(c)
    # deduplicate by link
    seen = set()
    uniq = []
    for r in recs:
        if r["link"] not in seen:
            uniq.append(r)
            seen.add(r["link"])
    return uniq[:top_n]

