"""Transparent resume-to-description matching. No automated hiring decisions."""
from pathlib import Path
import json,re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
SKILLS=json.loads((Path(__file__).parent/"skills.json").read_text())
PATTERNS={k:re.compile(r"(?<![\w])(?:"+ "|".join(re.escape(a) for a in sorted(v,key=len,reverse=True))+r")(?![\w])",re.I) for k,v in SKILLS.items()}
HEADINGS={"summary":"Summary","profile":"Summary","objective":"Summary","skills":"Skills","technical skills":"Skills","core skills":"Skills","experience":"Experience","work experience":"Experience","professional experience":"Experience","internships":"Experience","projects":"Projects","academic projects":"Projects","personal projects":"Projects","education":"Education","certifications":"Certifications","certificates":"Certifications","achievements":"Achievements"}
PREFERRED=re.compile(r"\b(preferred|nice to have|good to have|bonus|desirable|optional|advantage)\b",re.I)
REQUIRED=re.compile(r"\b(required|requirements|must have|essential|minimum qualifications|what you need|qualifications)\b",re.I)
def clean(s):return re.sub(r"[ \t]+"," ",s.strip())
def detect(text):
    return {skill:match for skill,pat in PATTERNS.items() if (match:=pat.search(text))}
def sectionize(text):
    sections={};current="Overview"
    for line in text.splitlines():
        n=clean(line).strip(":").lower()
        if n in HEADINGS:current=HEADINGS[n];sections.setdefault(current,[]);continue
        if clean(line):sections.setdefault(current,[]).append(clean(line))
    return [{"name":k,"text":"\n".join(v)} for k,v in sections.items() if v]
def requirement_map(jd):
    """Track requirement headings; inline preference overrides current context."""
    req={};kind="required"
    for line in jd.splitlines():
        if not line.strip():continue
        if PREFERRED.search(line):line_kind="preferred"
        elif REQUIRED.search(line):line_kind="required"
        else:line_kind=kind
        if len(line.strip())<100 and (line.strip().endswith(":") or not detect(line)) and (PREFERRED.search(line) or REQUIRED.search(line)):kind=line_kind
        for skill in detect(line):
            if skill not in req or line_kind=="required":req[skill]=line_kind
    return req
def evidence(text,skill):
    for line in text.splitlines():
        if PATTERNS[skill].search(line):return clean(line)[:350]
    return ""
def similarity(resume,jd):
    try:
        # Fit only on the two documents. Character n-grams reduce brittle word-boundary issues.
        mat=TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5),min_df=1,sublinear_tf=True,max_features=25000).fit_transform([resume,jd])
        return float(cosine_similarity(mat[0],mat[1])[0,0])
    except ValueError:return 0.0
def bullet_suggestions(resume):
    results=[];sections=sectionize(resume)
    candidates=[]
    for section in sections:
        if section["name"] not in ("Experience","Projects","Achievements"):continue
        for line in section["text"].splitlines():
            s=line.lstrip("•*–- ").strip()
            if len(s)>=36 and len(s)<=460:candidates.append(s)
    if not candidates:
        candidates=[line.strip("•*–- ") for line in resume.splitlines() if re.match(r"^\s*[•*–-]",line) and 36<=len(line)<=460]
    for s in dict.fromkeys(candidates):
        if re.match(r"^(responsible for|worked on|helped|involved in|assisted)\b",s,re.I): tip="Replace the vague opener with a specific action you actually performed; explain your contribution."
        elif not re.search(r"\d",s):tip="Add a verified outcome, scope or deliverable if you have one. Do not invent a metric."
        else: tip="Clarify how your action contributed to the stated result. Preserve the existing numbers and context."
        results.append({"original":s,"tip":tip})
        if len(results)>=8:break
    return results
def interview_questions(matched,missing,sections,jd):
    qs=[]
    for s in matched[:4]:
        qs.append({"type":"Technical / evidence","question":f"Describe a specific occasion when you used {s['skill']}. What was the problem, your contribution and how did you validate the result?","guide":"Answer with an actual example from your resume (situation, action, result). Explain trade-offs and verification."})
    for s in missing[:3]:
        qs.append({"type":"Learning / skill gap","question":f"How would you approach a task that requires {s['skill']} if you have not used it professionally?","guide":"Be honest about your experience. Explain the fundamentals you know, an initial learning plan and how you would test the solution."})
    qs += [{"type":"Project","question":"Walk me through one project on your resume: its objective, design choices, your personal contribution and one limitation.","guide":"Choose a real project; explain your work in the first person and use only outcomes you can verify."},{"type":"Behavioral","question":"Tell me about a time you faced a difficult problem or received feedback. What did you change?","guide":"Use STAR: situation, task, action, result. Share what you learned."},{"type":"Role motivation","question":"Which responsibilities in this job description are most aligned with your experience, and which would require learning?","guide":"Name the actual responsibilities, distinguish evidence from aspirations and show a learning plan."}]
    return qs
def analyze(resume,jd):
    if len(resume.strip())<40 or len(jd.strip())<30:raise ValueError("Provide a substantive resume (40+ characters) and job description (30+ characters).")
    found=detect(resume);req=requirement_map(jd)
    matched=[];missing=[]
    for skill,kind in sorted(req.items(),key=lambda item:(item[1]!="required",item[0])):
        item={"skill":skill,"priority":kind,"evidence":evidence(resume,skill)}
        (matched if skill in found else missing).append(item)
    total_weight=sum(2 if v=="required" else 1 for v in req.values())
    match_weight=sum(2 if x["priority"]=="required" else 1 for x in matched)
    coverage=match_weight/total_weight if total_weight else None
    sim=similarity(resume,jd)
    score=round(100*(.7*coverage+.3*sim)) if coverage is not None else round(100*sim)
    sections=sectionize(resume)
    return {"score":score,"coverage":round(100*coverage) if coverage is not None else None,"similarity":round(sim*100),"matched":matched,"missing":missing,
            "other_skills":sorted(set(found)-set(req)),"sections":sections,"suggestions":bullet_suggestions(resume),"questions":interview_questions(matched,missing,sections,jd),
            "required_count":sum(v=="required" for v in req.values()),"preferred_count":sum(v=="preferred" for v in req.values()),
            "recognized_count":len(req),"method":"70% weighted recognized-skill coverage + 30% character TF-IDF cosine similarity; required weight 2, preferred weight 1. When no recognized skills exist, score uses text similarity only."}
