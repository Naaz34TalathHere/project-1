import os, json, random
MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
os.makedirs(MODEL_DIR, exist_ok=True)
MODEL_PATH = os.path.join(MODEL_DIR, "lstm_roles.h5")
TOKENIZER_PATH = os.path.join(MODEL_DIR, "roles_tokenizer.json")

SEQUENCES = [
    ["Intern", "Junior Developer", "Developer", "Senior Developer", "Team Lead", "Engineering Manager"],
    ["Intern", "Data Analyst", "Data Scientist", "Senior Data Scientist", "ML Engineer"],
    ["Junior Developer", "Developer", "Senior Developer", "Tech Lead", "Architect"],
    ["Associate", "Analyst", "Senior Analyst", "Manager", "Senior Manager"],
    ["Intern", "Research Assistant", "Researcher", "Senior Researcher", "Research Lead"],
    ["Intern", "QA Engineer", "Senior QA", "QA Lead", "Test Manager"],
    ["Junior", "Developer", "Backend Developer", "Senior Backend Developer", "System Architect"],
    ["Intern", "Frontend Developer", "Frontend Engineer", "Frontend Lead"],
    ["Intern", "DevOps Engineer", "Senior DevOps Engineer", "Cloud Architect"]
]

TRANSITIONS = {}
for seq in SEQUENCES:
    for a,b in zip(seq, seq[1:]):
        TRANSITIONS.setdefault(a, {})
        TRANSITIONS[a][b] = TRANSITIONS[a].get(b,0)+1

def _markov_predict(title):
    if title in TRANSITIONS:
        nexts = TRANSITIONS[title]
        choices = list(nexts.keys()); weights=list(nexts.values())
        import random
        return random.choices(choices, weights=weights, k=1)[0]
    for seq in SEQUENCES:
        if title in seq:
            idx = seq.index(title)
            if idx < len(seq)-1:
                return seq[idx+1]
    return "Senior "+title if not title.lower().startswith("senior") else "Engineering Manager"

def train_lstm_model_if_needed(epochs=20):
    try:
        import numpy as np
        from tensorflow.keras.preprocessing.text import Tokenizer
        from tensorflow.keras.preprocessing.sequence import pad_sequences
        from tensorflow.keras.models import Sequential
        from tensorflow.keras.layers import Embedding, LSTM, Dense
        from tensorflow.keras.utils import to_categorical
    except Exception as e:
        raise RuntimeError("TensorFlow not available for LSTM training") from e
    all_roles = sorted(list({role for seq in SEQUENCES for role in seq}))
    tokenizer = Tokenizer(filters='', lower=False, split='|')
    tokenizer.fit_on_texts(all_roles)
    role_index = tokenizer.word_index
    X,y=[],[]
    for seq in SEQUENCES:
        for i in range(1,len(seq)):
            ids=[role_index[r] for r in seq[:i]]
            X.append(ids); y.append(role_index[seq[i]])
    maxlen = max(len(x) for x in X)
    X_pad = pad_sequences(X, maxlen=maxlen, padding='pre')
    y_cat = to_categorical(y, num_classes=len(role_index)+1)
    vocab_size = len(role_index)+1
    model = Sequential()
    model.add(Embedding(vocab_size, 32, input_length=maxlen))
    model.add(LSTM(64))
    model.add(Dense(vocab_size, activation='softmax'))
    model.compile(loss='categorical_crossentropy', optimizer='adam', metrics=['accuracy'])
    model.fit(X_pad, y_cat, epochs=epochs, verbose=0)
    model.save(MODEL_PATH)
    with open(TOKENIZER_PATH,'w',encoding='utf-8') as f:
        json.dump({'word_index': role_index, 'maxlen': maxlen}, f)

def predict_next_role_lstm(current_title):
    try:
        import numpy as np
        from tensorflow.keras.preprocessing.sequence import pad_sequences
        from tensorflow.keras.models import load_model
        if not os.path.exists(TOKENIZER_PATH) or not os.path.exists(MODEL_PATH):
            try:
                train_lstm_model_if_needed(epochs=10)
            except Exception:
                return _markov_predict(current_title)
        with open(TOKENIZER_PATH,'r',encoding='utf-8') as f:
            info=json.load(f)
        word_index = info['word_index']; maxlen=info['maxlen']
        match=None
        for r in word_index:
            if current_title.lower() in r.lower() or r.lower() in current_title.lower():
                match=r; break
        if not match:
            match=current_title.split()[0] if current_title else None
        if not match:
            return _markov_predict(current_title)
        seq_ids=[word_index.get(match,0)]
        X=pad_sequences([seq_ids], maxlen=maxlen, padding='pre')
        model=load_model(MODEL_PATH)
        preds=model.predict(X, verbose=0)[0]
        next_id=int(preds.argmax())
        inv={v:k for k,v in word_index.items()}
        return inv.get(next_id, _markov_predict(current_title))
    except Exception:
        return _markov_predict(current_title)

def predict_roles_from_skills(resume_skills, top_k=5):
    """Deterministic role prediction based on skill matches.
    Returns a list of (role, match_count, match_percentage) sorted by relevance.
    """
    # simple mapping of roles to required skills (can be extended)
    ROLE_SKILL_MAP = {
        "Data Scientist": ["python","pandas","numpy","machine learning","scikit-learn","statistics","sql"],
        "Data Analyst": ["excel","sql","tableau","power bi","python","data visualization","pandas"],
        "Backend Engineer": ["python","django","flask","sql","apis","postgresql","linux"],
        "Frontend Engineer": ["javascript","react","html","css","typescript"],
        "Machine Learning Engineer": ["python","tensorflow","pytorch","machine learning","deep learning","scikit-learn"],
        "DevOps Engineer": ["docker","kubernetes","linux","aws","ci/cd"],
        "Product Manager": ["communication","stakeholder","roadmap","analytics"],
        "QA Engineer": ["testing","selenium","automation","pytest"],
        "Business Analyst": ["sql","excel","power bi","requirements","stakeholder"],
    }
    resume_set = set([s.lower() for s in resume_skills])
    results = []
    for role, reqs in ROLE_SKILL_MAP.items():
        req_set = set([r.lower() for r in reqs])
        matched = resume_set.intersection(req_set)
        match_count = len(matched)
        pct = int(round((match_count / float(len(req_set))) * 100)) if req_set else 0
        results.append({"role": role, "match_count": match_count, "match_pct": pct, "matched": sorted(list(matched))})
    results = sorted(results, key=lambda x: (x["match_count"], x["match_pct"]), reverse=True)
    return results[:top_k]




# --- ML-based role predictor (TF-IDF + LogisticRegression) ---
def _build_synthetic_dataset(role_skill_map, samples_per_role=200):
    """Create synthetic text samples for each role by sampling required skills and adding noise."""
    texts = []
    labels = []
    for role, skills in role_skill_map.items():
        base = skills
        for i in range(samples_per_role):
            # sample a subset of required skills and add small noise
            selected = set(random.sample(base, k=max(1, min(len(base), random.randint(1, len(base))))))
            # add 0-2 random skills as noise
            noise = random.sample([s for s in sum([v for v in role_skill_map.values()], []) if s not in selected], k=min(2, max(0, len(base)//2)))
            txt = " ".join(list(selected) + noise)
            texts.append(txt)
            labels.append(role)
    return texts, labels

def train_role_classifier_if_needed(force_retrain=False):
    """Train a TF-IDF + LogisticRegression classifier and save it to models/role_clf.joblib"""
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        import joblib
    except Exception as e:
        # sklearn or joblib not available
        return None

    model_path = os.path.join(MODEL_DIR, 'role_clf.joblib')
    if os.path.exists(model_path) and not force_retrain:
        try:
            clf = joblib.load(model_path)
            return clf
        except Exception:
            pass

    # build dataset from ROLE_SKILL_MAP if present, else use SEQUENCES fallback
    role_skill_map = {}
    if 'CLUSTER_TO_ROLES' in globals():
        # try to invert CLUSTER_TO_ROLES into a small skill map using ROLE_SKILL_MAP from file if exists
        role_skill_map = globals().get('ROLE_SKILL_MAP', {})
    if not role_skill_map:
        # derive ROLE_SKILL_MAP from SEQUENCES by using role names and a small set of common skills
        # fallback small mapping
        role_skill_map = {
            "Data Scientist": ["python","pandas","numpy","machine learning","scikit-learn","sql"],
            "Data Analyst": ["excel","sql","tableau","power bi","python"],
            "Backend Engineer": ["python","django","flask","sql","apis"],
            "Frontend Engineer": ["javascript","react","html","css"],
            "Machine Learning Engineer": ["python","tensorflow","pytorch","deep learning"],
            "DevOps Engineer": ["docker","kubernetes","linux","aws"],
            "QA Engineer": ["testing","selenium","automation","pytest"]
        }

    texts, labels = _build_synthetic_dataset(role_skill_map, samples_per_role=200)
    # simple pipeline
    pipe = make_pipeline(TfidfVectorizer(), LogisticRegression(max_iter=500))
    pipe.fit(texts, labels)
    try:
        joblib.dump(pipe, model_path)
    except Exception:
        pass
    return pipe

def predict_role_ml_from_text(text, top_k=3):
    """Predict roles using the trained classifier and return top_k labels with probabilities."""
    try:
        import joblib
        model_path = os.path.join(MODEL_DIR, 'role_clf.joblib')
        if os.path.exists(model_path):
            clf = joblib.load(model_path)
        else:
            clf = train_role_classifier_if_needed()
        if clf is None:
            return []
        probs = None
        labels = None
        try:
            proba = clf.predict_proba([text])[0]
            labels = clf.classes_
            pairs = list(zip(labels, proba))
            pairs = sorted(pairs, key=lambda x: x[1], reverse=True)[:top_k]
            return [{"role": r, "prob": float(p)} for r,p in pairs]
        except Exception:
            pred = clf.predict([text])[0]
            return [{"role": pred, "prob": 1.0}]
    except Exception:
        return []
