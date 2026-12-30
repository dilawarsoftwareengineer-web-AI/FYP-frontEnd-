"""Editable sources of every figure. Run: python build_diagrams.py  (writes *.dot / *.svg here).
Then: node render.js  (SVG -> ../images/*.png). Colours follow the figures of the original document."""
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent
BLUE, GREEN, ORANGE, CREAM, NAVY = "#dbe5f1", "#dce9d0", "#f8dcb0", "#f4e6c8", "#1f4e79"
PINK, YELLOW, PURPLE = "#f4cccc", "#fff2cc", "#e2d9f3"
HEAD = ('digraph G {\n graph [fontname="Helvetica", fontsize=12, bgcolor=white, pad=0.2];\n'
        ' node [fontname="Helvetica", fontsize=11, shape=box, style="rounded,filled", fillcolor="%s", color="#44607f"];\n'
        ' edge [fontname="Helvetica", fontsize=9, color="#555555"];\n' % BLUE)
DOT = {}


def dot(name, body):
    DOT[name] = HEAD + body + "\n}\n"


def node(i, label, fill=None, shape=None):
    extra = (f', fillcolor="{fill}"' if fill else "") + (f", shape={shape}" if shape else "")
    return f' {i} [label="{label}"{extra}];\n'


def edges(*rows):
    return "".join(f' {a} -> {b}{f" [label=\"  {l}\"]" if l else ""};\n' for a, b, l in rows)


# ---------------------------------------------------------------- context
dot("context", ' layout=neato; overlap=false; splines=true; sep="+30";\n'
    + f' sys [label="Venture Bridge\\n(web platform)", shape=ellipse, style=filled, fillcolor="{NAVY}", fontcolor=white, width=2.6, height=1.3, pos="0,0!"];\n'
    + f' b [label="Business User", pos="4.2,2.4!", shape=box, style=filled];\n i [label="Investor", pos="4.6,0.9!", shape=box, style=filled];\n'
    + f' a [label="Administrator", pos="4.4,-0.8!", shape=box, style=filled];\n'
    + f' s [label="Email server\\n(SMTP)", pos="4.0,-2.4!", shape=box, style=filled, fillcolor="{CREAM}"];\n'
    + f' l [label="Language model server\\n(local, or a hosted API\\nif configured)", pos="0.2,-2.9!", shape=box, style=filled, fillcolor="{CREAM}"];\n'
    + f' o [label="Official FBR and SECP\\nportals (used by a person;\\nno API)", pos="-4.0,-1.8!", shape=box, style="filled,dashed", fillcolor="{CREAM}"];\n'
    + edges(("b", "sys", "profile, financials,\\ndocuments, messages"), ("sys", "b", "Trust Score, tier,\\nanalytics"),
            ("i", "sys", "preferences, search,\\nratings"), ("sys", "i", "matches, profiles"),
            ("a", "sys", "review decisions,\\nofficial checks"), ("sys", "a", "queue, alerts, audit"),
            ("sys", "s", "recovery and\\nnotification email"), ("sys", "l", "question + own records"),
            ("l", "sys", "answer"), ("a", "o", "manual lookup")))

# ---------------------------------------------------------------- use cases
ucs = ["UC-1\\nRegister and Log In", "UC-2\\nCreate / Manage\\nBusiness Profile", "UC-3\\nSubmit Documents\\nfor Verification",
       "UC-4\\nView AI\\nRecommendations", "UC-5\\nSearch and Filter", "UC-6\\nChat with\\nMatched Party",
       "UC-7\\nView Analytics and\\nFundability Report", "UC-8\\nRate and Review\\na Business", "UC-9\\nReview Verification\\nand Moderate",
       "UC-10\\nAsk the\\nAI Assistant"]
uc = ' rankdir=LR; nodesep=0.18; ranksep=1.3;\n node [shape=ellipse, style=filled];\n'
uc += ' b [label="Business User", shape=box, fillcolor=white];\n i [label="Investor", shape=box, fillcolor=white];\n'
uc += ' a [label="Administrator", shape=box, fillcolor=white];\n'
uc += ' subgraph cluster_s { label="Venture Bridge"; color="#1f4e79"; fontsize=13;\n' + "".join(
    f'  u{n+1} [label="{t}"];\n' for n, t in enumerate(ucs)) + " }\n"
for x in (1, 2, 3, 6, 7, 10):
    uc += f" b -> u{x} [arrowhead=none];\n"
for x in (1, 4, 5, 6, 7, 8, 10):
    uc += f" i -> u{x} [arrowhead=none];\n"
for x in (1, 9, 10):
    uc += f" u{x} -> a [arrowhead=none];\n"
dot("usecase", uc)

# ---------------------------------------------------------------- architecture
def cluster(name, title, fill, items, cols=3):
    s = f' subgraph cluster_{name} {{ label="{title}"; style="rounded,filled"; fillcolor="{fill}"; color="#44607f";\n'
    ids = [f"{name}{k}" for k in range(len(items))]
    s += "".join(f'  {i} [label="{t}", width=2.3, height=0.55];\n' for i, t in zip(ids, items))
    for c in range(cols):
        col = ids[c::cols]
        s += "".join(f"  {x} -> {y} [style=invis];\n" for x, y in zip(col, col[1:]))
    return s + " }\n"


arch = " compound=true; newrank=true; nodesep=0.2; ranksep=0.45;\n"
arch += cluster("p", "Presentation layer: Next.js 16 / React 19 / TypeScript / Tailwind CSS (browser)", "#eef3fa",
                ["Public website and\\nauthentication", "Business portal", "Investor portal", "Administration portal",
                 "Secure chat\\n(encrypts in browser)", "Charts and\\nAI assistant"])
arch += cluster("s", "Application layer: FastAPI (REST + WebSocket), JWT cookie, CSRF, role checks", "#eef5e8",
                ["Authentication\\n(M-1)", "Profiles\\n(M-2, M-3)", "Verification and\\nTrust Score (M-4)",
                 "Recommendation and\\nTier (M-5, M-6)", "Search (M-7)\\nReviews (M-11)", "Chat (M-8)\\nNotifications",
                 "Analytics, prediction,\\nassistant (M-9, M-10)", "Administration\\n(M-12)", "Job worker\\n(separate process)"])
arch += cluster("d", "Data and AI layer", "#fdf0dd",
                ["PostgreSQL 15\\naccounts, profiles, scores,\\nmessages, financial records", "MongoDB 7 GridFS\\nencrypted uploaded files\\nand OCR text",
                 "MongoDB 7\\naudit mirror and\\napplication logs", "Tesseract OCR\\n+ OpenCV", "scikit-learn models\\n(v1, v2, v3)",
                 "llama.cpp\\nlanguage model"])
arch += "".join(f" p{3+c} -> s{c} [style=invis];\n s{6+c} -> d{c} [style=invis];\n" for c in range(3))
arch += ' p4 -> s1 [ltail=cluster_p, lhead=cluster_s, label="  HTTPS and WSS through Nginx"];\n'
arch += ' s7 -> d1 [ltail=cluster_s, lhead=cluster_d, label="  SQL, Mongo driver, library calls"];\n'
dot("architecture", arch)

# ---------------------------------------------------------------- activity: verification
act = " nodesep=0.35;\n"
act += ' s [shape=circle, label="", width=0.2, fillcolor=black];\n e [shape=doublecircle, label="", width=0.18, fillcolor=black];\n'
act += (node("u", "Business user uploads\\ndocuments") + node("v", "Valid type and size?", shape="diamond")
        + node("rej", "Refuse the file and\\nshow the reason") + node("st", "Encrypt and store\\nin GridFS")
        + node("ocr", "Read text with OCR\\n(Tesseract; EasyOCR if installed)") + node("r", "Readable and right\\nkind of document?", shape="diamond")
        + node("ask", "Mark unreadable or failed;\\nask for a clearer copy") + node("cmp", "Extract fields; compare with profile\\n(Levenshtein similarity)")
        + node("rules", "Rule checks: CNIC, registration,\\nNTN, expiry, QR or barcode") + node("score", "Trust Score =\\nround(100 x (0.45S + 0.35V + 0.20C))")
        + node("fr", "Any fraud indicator\\nor open rule check?", shape="diamond") + node("hold", "Badge = Pending\\n(administrator review)", YELLOW)
        + node("th", "Score >= 70 and all 3\\nrequired documents readable?", shape="diamond") + node("ver", "Badge = Verified", GREEN)
        + node("pen", "Badge = Pending", YELLOW) + node("rt", "Store score history; re-tier;\\nclear cached recommendations"))
act += edges(("s", "u", ""), ("u", "v", ""), ("v", "rej", "no"), ("v", "st", "yes"), ("st", "ocr", ""), ("ocr", "r", ""),
             ("r", "ask", "no"), ("r", "cmp", "yes"), ("cmp", "rules", ""), ("rules", "score", ""), ("ask", "score", "counts as 0"),
             ("score", "fr", ""), ("fr", "hold", "yes"), ("fr", "th", "no"), ("th", "ver", "yes"), ("th", "pen", "no"),
             ("hold", "rt", ""), ("ver", "rt", ""), ("pen", "rt", ""), ("rt", "e", ""))
dot("activity_verification", act)

# ---------------------------------------------------------------- state: badge
st = " rankdir=TB; nodesep=0.9;\n"
st += ' s [shape=circle, label="", width=0.2, style=filled, fillcolor=black];\n'
st += node("n", "Not Verified", PINK) + node("p", "Pending", YELLOW) + node("v", "Verified", GREEN)
st += edges(("s", "n", "business registers"), ("n", "p", "documents processed: below 70,\\nfewer than 3 readable,\\nor flagged"),
            ("n", "v", "score >= 70, 3 readable,\\nno flag"), ("p", "v", "re-upload passes, or\\nadministrator approves"),
            ("v", "p", "new flag, or documents\\nor identity fields change"), ("p", "n", "administrator rejects, or\\nall documents removed"),
            ("v", "n", "administrator revokes"))
dot("state_badge", st)

# ---------------------------------------------------------------- DFD level 1
dfd = " layout=dot; rankdir=TB; nodesep=0.25; ranksep=0.8;\n"
dfd += "".join(node(i, t, shape="box") for i, t in (("B", "Business User"), ("I", "Investor"), ("A", "Administrator")))
dfd += "".join(f' p{n} [label="{t}", shape=ellipse, style=filled];\n' for n, t in enumerate(
    ["1.0 Manage\\nAccounts", "2.0 Manage\\nProfiles", "3.0 Verify\\nDocuments", "4.0 Match, Rank\\nand Search",
     "5.0 Predict and\\nVisualise", "6.0 Secure\\nChat", "7.0 Rate, Review\\nand Administer", "8.0 AI\\nAssistant"], 1))
dfd += "".join(f' d{n} [label="D{n} {t}", shape=cds, style=filled, fillcolor="{ORANGE}"];\n' for n, t in enumerate(
    ["Users", "Profiles and\\nfinancials", "Encrypted files\\n(GridFS)", "Scores, tiers and\\nrecommendations", "Messages\\n(ciphertext)", "Reviews and\\naudit records"], 1))
dfd += edges(("B", "p1", "credentials"), ("I", "p1", ""), ("p1", "d1", ""), ("B", "p2", "profile, figures"), ("I", "p2", "preferences"),
             ("p2", "d2", ""), ("B", "p3", "documents"), ("p3", "d3", ""), ("d2", "p3", ""), ("p3", "d4", "score, badge"),
             ("d2", "p4", ""), ("d4", "p4", ""), ("p4", "I", "ranked list"), ("d2", "p5", ""), ("p5", "B", "analytics"),
             ("B", "p6", "message"), ("p6", "d5", ""), ("p6", "I", ""), ("I", "p7", "rating"), ("A", "p7", "decisions"),
             ("p7", "d6", ""), ("B", "p8", "question"), ("d2", "p8", "own records"))
dot("dfd", dfd)

# ---------------------------------------------------------------- navigation
nav = " rankdir=LR; nodesep=0.12;\n" + node("h", "Public website /\\nLogin")
for root, title, fill, kids in (
        ("bd", "Business\\nDashboard", GREEN, ["Profile and\\nFinancials", "Verification Centre", "Analytics and\\nFundability Report", "Tier and Ranking",
                                             "Investors and\\nInterest", "Messages and Reviews", "AI Assistant and\\nSettings"]),
        ("id", "Investor\\nDashboard", ORANGE, ["Investor Profile", "Discover and Search", "Recommendations\\nand Rankings",
                                              "Business View and\\nComparison", "Portfolio", "Messages and\\nReviews"]),
        ("ad", "Admin\\nDashboard", PINK, ["Verification Queue", "Users, Businesses,\\nInvestors", "Fraud Alerts and\\nFBR Lists",
                                          "Moderation and\\nReports", "Audit, Analytics,\\nModels, Jobs"])):
    nav += node(root, title, fill) + f" h -> {root};\n"
    for k, t in enumerate(kids):
        nav += node(f"{root}{k}", t, fill) + f" {root} -> {root}{k};\n"
dot("navigation", nav)

# ---------------------------------------------------------------- deployment
dep = " rankdir=TB; nodesep=0.45;\n" + node("br", "Web browser", CREAM)
dep += ' subgraph cluster_h { label="Docker Compose host"; style=rounded; color="#1f4e79";\n'
dep += (node("ng", "nginx 1.27\\nports 80 / 443 (TLS)") + node("fe", "frontend\\nNext.js server :3000") + node("be", "backend\\nFastAPI / Uvicorn :8000", GREEN)
        + node("wk", "worker\\njob queue and periodic jobs", GREEN) + node("pg", "postgres:15\\nvolume pgdata", ORANGE, "cylinder")
        + node("mg", "mongo:7\\nvolume mongodata\\nfiles (GridFS), logs", ORANGE, "cylinder")
        + node("llm", "llm (llama.cpp)\\noptional free service", CREAM) + node("mp", "mailpit (test mail)\\noptional free service", CREAM))
dep += " }\n"
dep += edges(("br", "ng", "HTTPS / WSS"), ("ng", "fe", "pages"), ("ng", "be", "/api and /ws"), ("be", "pg", ""), ("be", "mg", ""),
             ("wk", "pg", ""), ("wk", "mg", ""), ("be", "llm", "HTTP"), ("be", "mp", "SMTP"))
dot("deployment", dep)

# ---------------------------------------------------------------- data storage
sto = " rankdir=LR; nodesep=0.25;\n" + node("api", "FastAPI services\\nand job worker", GREEN)
sto += (node("pg", "PostgreSQL 15 (system of record)\\n53 tables: accounts, profiles, financial records,\\nverification results, scores, predictions,\\nmessages, reviews, audit log", ORANGE, "cylinder")
        + node("fs", "MongoDB GridFS bucket 'vault'\\nuploaded documents and OCR text,\\nAES-256-GCM encrypted", ORANGE, "cylinder")
        + node("lg", "MongoDB collections\\naudit-log mirror, application logs,\\nanalytics events", ORANGE, "cylinder"))
sto += edges(("api", "pg", "SQLAlchemy"), ("api", "fs", "encrypt / decrypt"), ("api", "lg", "append"))
sto += ' pg -> fs [style=dashed, arrowhead=none, label="  storage_key"];\n'
dot("storage", sto)

# ---------------------------------------------------------------- AI pipeline
ai = " rankdir=LR; nodesep=0.2;\n"
for k, (inp, meth, out) in enumerate((
        ("Document images", "OpenCV cleaning +\\nTesseract OCR +\\nrules", "Fields and checks\\nfor the Trust Score"),
        ("Investor text and\\nbusiness text", "TF-IDF + cosine\\nsimilarity + stage\\nand amount fit", "Match score"),
        ("Growth, margin, age,\\nTrust Score, rating,\\nticket fit", "v1 logistic regression\\n(synthetic training data)", "Funding probability\\nand risk category"),
        ("Revenue, margin, age,\\nfunding sought", "v2 gradient boosting\\n(US SEC filings)\\nexperimental", "Second opinion,\\nnever merged"),
        ("Financial ratios", "v3 local outlier factor\\n(PSX companies)\\nexperimental", "'Unusual figures' note"),
        ("Question and the\\nuser's own records", "Local language model\\nwith fixed platform facts", "Assistant answer"))):
    ai += node(f"i{k}", inp, BLUE) + node(f"m{k}", meth, GREEN) + node(f"o{k}", out, ORANGE) + edges((f"i{k}", f"m{k}", ""), (f"m{k}", f"o{k}", ""))
dot("ai_components", ai)

# ---------------------------------------------------------------- class diagram
def cls(name, attrs, ops=()):
    a = "".join(f"{x}\\l" for x in attrs)
    o = "".join(f"{x}\\l" for x in ops)
    return f' {name} [shape=record, style=filled, fontsize=10, label="{{{name}|{a}{("|" + o) if ops else ""}}}"];\n'


cl = " rankdir=TB; nodesep=0.3; ranksep=0.6;\n"
cl += cls("User", ["id", "email", "password_hash", "role", "is_active", "token_version"])
cl += cls("BusinessProfile", ["name, owner_name, owner_cnic (encrypted)", "sector, business_type, year", "funding_sought, trust_score", "badge, tier, tier_score"])
cl += cls("InvestorProfile", ["display_name, stages", "ticket_min, ticket_max", "interest_text"])
cl += cls("FinancialRecord", ["year, revenue, profit_margin", "growth_rate, cash_balance", "monthly_expenses"])
cl += cls("VerificationDocument", ["doc_type, sha256", "storage_key, status"])
cl += cls("VerificationResult", ["similarity, rules_passed", "findings"])
cl += cls("TrustScoreRecord", ["score, badge, source"])
cl += cls("TrustEngine", ["weights 0.45, 0.35, 0.20"], ["extract_fields()", "compare_document()", "trust_score()", "fraud_indicators()"])
cl += cls("RecommendationScorer", ["weights 0.5, 0.3, 0.2"], ["rank()"])
cl += cls("TierRanker", ["TierConfig"], ["assign_tier()", "recompute_tier()"])
cl += cls("FundingPredictor", ["model version"], ["predict_proba()", "explain()"])
cl += cls("Conversation", ["participants"]) + cls("Message", ["ciphertext, sent_at"]) + cls("Review", ["stars, text, status"])
for a, b, l in (("User", "BusinessProfile", "0..1"), ("User", "InvestorProfile", "0..1"), ("BusinessProfile", "FinancialRecord", "0..*"),
                ("BusinessProfile", "VerificationDocument", "0..*"), ("VerificationDocument", "VerificationResult", "0..*"),
                ("BusinessProfile", "TrustScoreRecord", "0..*"), ("BusinessProfile", "Review", "0..*"), ("InvestorProfile", "Conversation", "0..*"),
                ("BusinessProfile", "Conversation", "0..*"), ("Conversation", "Message", "0..*")):
    cl += f' {a} -> {b} [arrowhead=none, label="  {l}"];\n'
for a, b in (("TrustEngine", "VerificationResult"), ("TrustEngine", "TrustScoreRecord"), ("RecommendationScorer", "InvestorProfile"),
             ("TierRanker", "BusinessProfile"), ("FundingPredictor", "BusinessProfile")):
    cl += f" {a} -> {b} [style=dashed];\n"
dot("class", cl)


# ---------------------------------------------------------------- sequence diagrams (plain SVG)
def sequence(actors, messages):
    gap, top, step = 175, 50, 38
    w, h = gap * len(actors) + 60, top + step * (len(messages) + 1) + 20
    x = {a: 10 + gap // 2 + i * gap for i, a in enumerate(actors)}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="Helvetica,Arial" font-size="11.5">',
         '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0 0L10 5L0 10z" fill="#2e5c8a"/></marker></defs>', f'<rect width="{w}" height="{h}" fill="white"/>']
    for a in actors:
        s.append(f'<line x1="{x[a]}" y1="{top}" x2="{x[a]}" y2="{h-10}" stroke="#999" stroke-dasharray="5 4"/>')
        s.append(f'<rect x="{x[a]-70}" y="10" width="140" height="34" fill="{BLUE}" stroke="#2e5c8a"/>')
        s.append(f'<text x="{x[a]}" y="31" text-anchor="middle" font-weight="bold">{escape(a)}</text>')
    for n, (a, b, text) in enumerate(messages, 1):
        y = top + n * step
        dash = ' stroke-dasharray="6 3"' if text.startswith("<") else ""
        label = escape(f"{n}. {text.lstrip('<')}")
        if a == b:
            s.append(f'<path d="M{x[a]} {y-12}h28v14h-26" fill="none" stroke="#2e5c8a" marker-end="url(#a)"/>')
            s.append(f'<text x="{x[a]+34}" y="{y-2}" stroke="white" stroke-width="4" paint-order="stroke">{label}</text>')
        else:
            s.append(f'<line x1="{x[a]}" y1="{y}" x2="{x[b]}" y2="{y}" stroke="#2e5c8a"{dash} marker-end="url(#a)"/>')
            s.append(f'<text x="{(x[a]+x[b])/2}" y="{y-5}" text-anchor="middle" stroke="white" stroke-width="4" paint-order="stroke">{label}</text>')
    return "".join(s) + "</svg>"


B, UI, API, OCR, PG, FS = "Business User", "Web UI", "FastAPI", "OCR and rules", "PostgreSQL", "GridFS"
SVG = {
    "seq_verification": sequence([B, UI, API, FS, OCR, PG], [
        (B, UI, "choose document"), (UI, API, "POST /api/documents"), (API, API, "check type, size"), (API, FS, "store encrypted file"),
        (API, PG, "document row, job"), (API, FS, "read and decrypt"), (API, OCR, "clean image, read text"), (OCR, API, "<fields, rule results"),
        (API, FS, "store OCR text"), (API, API, "Trust Score, flags"), (API, PG, "results, score history, badge"),
        (API, UI, "<status"), (UI, B, "<score, badge, problems")]),
    "seq_recommendation": sequence(["Investor", UI, API, "Scoring (TF-IDF)", PG], [
        ("Investor", UI, "open recommendations"), (UI, API, "GET /api/recommendations"), (API, PG, "preferences, Verified businesses"),
        (PG, API, "<profiles"), (API, "Scoring (TF-IDF)", "rank()"), ("Scoring (TF-IDF)", API, "<S, T, A, score"),
        (API, PG, "cache ranking"), (API, UI, "<ranked page with reasons"), (UI, "Investor", "<cards with match and tier")]),
    "seq_chat": sequence(["Sender browser", "FastAPI / WebSocket", PG, "Receiver browser"], [
        ("Sender browser", "Sender browser", "unlock key with passphrase"), ("Sender browser", "Sender browser", "encrypt message"),
        ("Sender browser", "FastAPI / WebSocket", "ciphertext"), ("FastAPI / WebSocket", "FastAPI / WebSocket", "session, match check"),
        ("FastAPI / WebSocket", PG, "store ciphertext"), ("FastAPI / WebSocket", "Receiver browser", "push ciphertext"),
        ("Receiver browser", "Receiver browser", "decrypt and show"), ("FastAPI / WebSocket", "Sender browser", "<stored (acknowledgement)")]),
}

if __name__ == "__main__":
    for name, src in DOT.items():
        (HERE / f"{name}.dot").write_text(src, encoding="utf-8")
    for name, src in SVG.items():
        (HERE / f"{name}.svg").write_text(src, encoding="utf-8")
    print(len(DOT), "dot,", len(SVG), "sequence diagrams")
