"""DEV LAB. Run locally with python server.py, or serve application using WSGI."""
import argparse
import hashlib
import hmac
import io
import json
import logging
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from contextlib import closing
from http import HTTPStatus
from http.cookies import SimpleCookie, CookieError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError
from wsgiref.simple_server import make_server
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get("DEVLAB_DB", ROOT / "data" / "devlab.sqlite3"))
COOKIE = "devlab_session"
XP = 100
SESSION_TTL = 86400 * 30
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE,
 password TEXT, admin INTEGER NOT NULL DEFAULT 0, track TEXT NOT NULL DEFAULT '개발 기초');
CREATE TABLE IF NOT EXISTS sessions (
 token TEXT PRIMARY KEY, user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, expiry INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS session_expiry ON sessions(expiry);
CREATE TABLE IF NOT EXISTS progress (
 user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE, day INTEGER NOT NULL,
 choice INTEGER, setting INTEGER, done INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY(user,day));
CREATE TABLE IF NOT EXISTS goals (user INTEGER PRIMARY KEY REFERENCES users, course TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS week_notes (
 user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 course TEXT NOT NULL, week INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '',
 done INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(user,course,week));
CREATE TABLE IF NOT EXISTS week_reviews (
 user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 course TEXT NOT NULL, week INTEGER NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('draft','submitted','approved','needs_revision')),
 feedback TEXT NOT NULL DEFAULT '', reviewer INTEGER REFERENCES users,
 updated INTEGER NOT NULL, PRIMARY KEY(user,course,week));
CREATE TABLE IF NOT EXISTS week_checks (
 user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 course TEXT NOT NULL, week INTEGER NOT NULL, updated INTEGER NOT NULL,
 PRIMARY KEY(user,course,week));
CREATE TABLE IF NOT EXISTS code_drafts (
 user INTEGER NOT NULL REFERENCES users ON DELETE CASCADE,
 course TEXT NOT NULL, day INTEGER NOT NULL, code TEXT NOT NULL,
 PRIMARY KEY(user,course,day));
CREATE TABLE IF NOT EXISTS evidence (user INTEGER REFERENCES users, course TEXT NOT NULL, day INTEGER NOT NULL, body TEXT NOT NULL, PRIMARY KEY(user,course,day));
CREATE TABLE IF NOT EXISTS notebooks (user INTEGER REFERENCES users, course TEXT, draft TEXT NOT NULL, PRIMARY KEY(user,course));
CREATE TABLE IF NOT EXISTS bookmarks (user INTEGER REFERENCES users, course TEXT, day INTEGER, PRIMARY KEY(user,course));
CREATE TABLE IF NOT EXISTS resume (user INTEGER PRIMARY KEY REFERENCES users ON DELETE CASCADE, day INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS posts (
 id INTEGER PRIMARY KEY, user INTEGER NOT NULL REFERENCES users, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS content (day INTEGER PRIMARY KEY,title TEXT NOT NULL,concept TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS limits (bucket TEXT PRIMARY KEY,hits INTEGER NOT NULL, expiry INTEGER NOT NULL);
"""


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)


class ApiError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def field(data, key, minimum, maximum, strip=True):
    value = data.get(key)
    if not isinstance(value, str):
        raise ApiError(400, "입력값을 확인해 주세요.")
    value = value.strip() if strip else value
    if not minimum <= len(value) <= maximum:
        raise ApiError(400, f"입력 길이는 {minimum}~{maximum}자입니다.")
    return value


def idx(data, key, count):
    value = data.get(key)
    if type(value) is not int or not 0 <= value < count:
        raise ApiError(400, "선택 항목을 확인해 주세요.")
    return value


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def password_hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def rate(db, bucket, maximum, window):
    now = int(time.time())
    db.execute("DELETE FROM limits WHERE expiry<=?", (now,))
    row = db.execute("""INSERT INTO limits VALUES(?,1,?)
        ON CONFLICT(bucket) DO UPDATE SET hits=hits+1 RETURNING hits""", (digest(bucket), now+window)).fetchone()
    db.commit()
    if row[0] > maximum:
        raise ApiError(429, "잠시 후 다시 시도해 주세요.")


COURSES = {"cafe": 0, "web": 1000, "auto": 2000, "ops": 3000, "professional": 4000, "ai": 5000}
KITS = {"cafe": "cafe-orders", "web": "web-portfolio", "auto": "python-automation",
        "ops": "service-ops", "professional": "java-orders", "ai": "python-ai"}
BOOKS = {"web": "01-web.md", "auto": "02-automation.md", "ops": "03-operations.md",
         "cafe": "04-cafe.md", "professional": "05-professional.md", "ai": "06-ai.md"}
FINAL_PROJECTS = {"web": 0, "auto": 1, "ops": 2, "cafe": 3, "professional": 4, "ai": 5}


def final_project(course):
    projects = json.loads((ROOT / "final_projects.json").read_text(encoding="utf-8"))["projects"]
    project = projects[FINAL_PROJECTS[course]]
    # Keep the page payload immutable from the caller's perspective and expose
    # only the selected course project to the current learner.
    return project

def course_for(db, uid):
    row = db.execute("SELECT course FROM goals WHERE user=?", (uid,)).fetchone()
    return row["course"] if row else "cafe"

def course_material(db, course):
    def read(name):
        return json.loads((ROOT / name).read_text(encoding="utf-8"))
    if course == "cafe":
        material = {"lessons":read("curriculum.json"), "weeks":read("weeks.json")}
    else:
        material = read(course + ".json")
    base = COURSES[course]
    for row in db.execute("SELECT * FROM content WHERE day BETWEEN ? AND ?", (base,base+len(material["lessons"])-1)):
        material["lessons"][row["day"]-base].update(title=row["title"], concept=row["concept"])
    return material


def cookie_token(env):
    jar = SimpleCookie()
    try:
        jar.load(env.get("HTTP_COOKIE", ""))
    except CookieError:
        return ""
    return jar[COOKIE].value if COOKIE in jar else ""


def session(db, env, headers, user_id=None):
    token = cookie_token(env)
    now = int(time.time())
    if user_id is None:
        row = db.execute("SELECT users.* FROM sessions JOIN users ON users.id=sessions.user WHERE token=? AND expiry>?",
                         (digest(token), now)).fetchone()
        if row:
            return row
        if env["REQUEST_METHOD"] != "GET":
            raise ApiError(401, "세션이 만료됐습니다. 새로고침해 주세요.")
        rate(db, "guest:" + env.get("REMOTE_ADDR", ""), 300, 3600)
        user_id = db.execute("INSERT INTO users(name) VALUES(?)", ("학습자-" + secrets.token_hex(6),)).lastrowid
    db.execute("DELETE FROM sessions WHERE token=? OR expiry<=?", (digest(token), now))
    fresh = secrets.token_urlsafe(32)
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (digest(fresh), user_id, now+SESSION_TTL))
    secure = "; Secure" if os.getenv("DEVLAB_HTTPS") == "1" or env.get("wsgi.url_scheme") == "https" else ""
    headers.append(("Set-Cookie", f"{COOKIE}={fresh}; Path=/; Max-Age={SESSION_TTL}; HttpOnly; SameSite=Lax{secure}"))
    return db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()


def state(db, user):
    course = course_for(db, user["id"])
    material = course_material(db, course)
    lessons = material["lessons"]
    base = COURSES[course]
    progress = {str(r["day"]-base): {"choice": r["choice"], "setting": r["setting"], "done": bool(r["done"])}
                for r in db.execute("SELECT * FROM progress WHERE user=? AND day BETWEEN ? AND ?", (user["id"], base,base+len(lessons)-1))}
    xp = db.execute("SELECT COUNT(*) FROM progress WHERE user=? AND done=1",(user["id"],)).fetchone()[0]*XP
    ranking = db.execute("""SELECT name,COALESCE(SUM(done),0)*? AS xp FROM users
        LEFT JOIN progress ON progress.user=users.id WHERE password IS NOT NULL
        GROUP BY users.id ORDER BY xp DESC,users.id LIMIT 100""", (XP,))
    posts = db.execute("SELECT name,body FROM posts JOIN users ON users.id=posts.user ORDER BY posts.id DESC LIMIT 100")
    resume = db.execute("SELECT day FROM bookmarks WHERE user=? AND course=?", (user["id"],course)).fetchone()
    draft = db.execute("SELECT draft FROM notebooks WHERE user=? AND course=?", (user["id"],course)).fetchone()
    chosen = db.execute("SELECT 1 FROM goals WHERE user=?", (user["id"],)).fetchone()
    if not resume and course=="cafe":
        resume = db.execute("SELECT day FROM resume WHERE user=?", (user["id"],)).fetchone()
    reviews = {str(r["week"]): {"status":r["status"], "feedback":r["feedback"], "updated":r["updated"]}
               for r in db.execute("SELECT week,status,feedback,updated FROM week_reviews WHERE user=? AND course=?",(user["id"],course))}
    checks = {str(r["week"]):r["updated"] for r in db.execute(
        "SELECT week,updated FROM week_checks WHERE user=? AND course=?",(user["id"],course))}
    review_queue = []
    if user["admin"]:
        review_queue = [dict(r) for r in db.execute("""SELECT wr.user, u.name, wr.course, wr.week, wn.note, wr.updated
          FROM week_reviews wr JOIN week_notes wn ON wn.user=wr.user AND wn.course=wr.course AND wn.week=wr.week
          JOIN users u ON u.id=wr.user WHERE wr.status='submitted' ORDER BY wr.updated, wr.user LIMIT 100""")]
        course_cache = {}
        for item in review_queue:
            if item["course"] not in course_cache:
                course_cache[item["course"]] = course_material(db,item["course"])["weeks"]
            chapter = course_cache[item["course"]][item["week"]]
            item["title"] = chapter["title"]
            item["mastery"] = chapter["lesson"].get("mastery",chapter["outcome"])
    return {"course":course, "finalProject":final_project(course), "draft":draft[0] if draft else None, "chosen":bool(chosen or progress), "resumeDay":resume["day"] if resume else None, "user":{"name": user["name"], "admin":bool(user["admin"]), "guest":user["password"] is None,
                    "xp":xp, "level":xp//300+1, "track":user["track"]},
            "weekNotes":{str(r["week"]):{"note":r["note"],"done":bool(r["done"])} for r in db.execute("SELECT week,note,done FROM week_notes WHERE user=? AND course=?",(user["id"],course))},"weekReviews":reviews,"weekChecks":checks,"reviewQueue":review_queue,"codeDrafts":{str(r["day"]):r["code"] for r in db.execute("SELECT day,code FROM code_drafts WHERE user=? AND course=?",(user["id"],course))},"evidence":{str(r["day"]):r["body"] for r in db.execute("SELECT day,body FROM evidence WHERE user=? AND course=?",(user["id"],course))},"progress":progress,"ranking":list(map(dict,ranking)),"posts":list(map(dict,posts)),
            "lessons":[{k:v for k,v in l.items() if k!="answer"} for l in lessons],
            "weeks":material["weeks"], "knowledge":json.loads((ROOT / "knowledge.json").read_text(encoding="utf-8"))}


def mentor(db, user, lesson, day, message):
    record = db.execute("SELECT choice,setting FROM progress WHERE user=? AND day=?", (user["id"], day)).fetchone()
    lab = lesson["lab"]
    setting = record["setting"] if record else None
    selected = "" if setting is None else f"‘{lab['values'][setting]}’ 설정에서 결과는 ‘{lab['outputs'][setting]}’입니다. "
    hint = selected + lesson["hint"]
    live = os.getenv("DEVLAB_AI_ENABLED") == "1" and os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL")
    if not live:
        return {"reply":hint, "mode":"lesson"}
    if user["password"] is None:
        return {"reply":hint, "mode":"lesson"}
    rate(db, "ai:" + str(user["id"]), 12, 3600)
    payload = {"model":os.environ["OPENAI_MODEL"], "store":False, "max_output_tokens":400,
               "instructions":"한국어로 설명하는 시니어 개발자 멘토. 이번 실습을 기준으로 짧은 설명과 다음 실험 한 가지를 제안하세요.",
               "input":json.dumps({"lesson":lesson["concept"], "track":user["track"], "hint":hint, "question":message},ensure_ascii=False)}
    req = Request("https://api.openai.com/v1/responses", data=json.dumps(payload).encode(),
                  headers={"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"],"Content-Type":"application/json"})
    try:
        with urlopen(req, timeout=15) as res:
            result = json.load(res)
        reply = " ".join(part["text"] for item in result.get("output",[]) for part in item.get("content",[])
                         if part.get("type")=="output_text").strip()
        if reply:
            return {"reply":reply,"mode":"ai"}
    except (URLError, TimeoutError, ValueError, OSError, KeyError):
        pass
    return {"reply":hint, "mode":"fallback"}


def week_mentor(db, user, course, week, message):
    chapter=course_material(db,course)["weeks"][week]
    lesson=chapter["lesson"]
    steps=lesson.get("walkthrough") or lesson.get("steps") or []
    hint=(f"먼저 {steps[0] if steps else lesson['task']} 다음으로 {lesson.get('pitfall', lesson['check'])} "
          f"확인할 기준은 ‘{lesson.get('mastery', lesson['check'])}’입니다. "
          "예상 결과와 실제 결과가 달랐던 입력 하나를 기록해 보세요.")
    live=os.getenv("DEVLAB_AI_ENABLED")=="1" and os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL")
    if not live or user["password"] is None:
        return {"reply":hint,"mode":"lesson"}
    rate(db,"ai:"+str(user["id"]),12,3600)
    payload={"model":os.environ["OPENAI_MODEL"],"store":False,"max_output_tokens":450,
             "instructions":"한국어로 답하는 시니어 개발자 교육 멘토. 현재 주차의 목표와 실패 사례를 기준으로 원인을 짚고 학습자가 직접 실행할 다음 실험 하나를 제안하세요. 정답 코드를 대신 완성하지 마세요.",
             "input":json.dumps({"course":course,"week":week+1,"title":chapter["title"],
                "concept":lesson.get("body",lesson["explanation"]),"task":lesson["task"],
                "steps":steps,"pitfall":lesson.get("pitfall"),"mastery":lesson.get("mastery"),
                "question":message},ensure_ascii=False)}
    req=Request("https://api.openai.com/v1/responses",data=json.dumps(payload).encode(),
                headers={"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"],"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=15) as res:
            result=json.load(res)
        reply=" ".join(part["text"] for item in result.get("output",[]) for part in item.get("content",[])
                       if part.get("type")=="output_text").strip()
        if reply:return {"reply":reply,"mode":"ai"}
    except (URLError,TimeoutError,ValueError,OSError,KeyError):
        pass
    return {"reply":hint,"mode":"fallback"}


def handle_api(db, path, data, env, headers):
    user = session(db, env, headers)
    uid = user["id"]
    if env["REQUEST_METHOD"]=="GET":
        return state(db,user)
    result = {"ok":True}
    if path in ("register", "login"):
        name = field(data,"name",2,24)
        password = field(data,"password",8,128,False)
        if not re.fullmatch(r"[\w가-힣 .-]+", name) or name.startswith("학습자-"):
            raise ApiError(400, "이름에는 한글·영문·숫자·공백·마침표·하이픈·밑줄을 사용할 수 있습니다.")
        rate(db, "auth:" + env.get("REMOTE_ADDR",""), 50, 900)
        if path=="register":
            if user["password"] is not None:
                raise ApiError(409, "이미 가입한 계정입니다.")
            salt = secrets.token_hex(16)
            hashed = salt + ":" + password_hash(password,salt)
            try:
                updated=db.execute("UPDATE users SET name=?, password=? WHERE id=? AND password IS NULL",(name,hashed,uid))
            except sqlite3.IntegrityError:
                raise ApiError(409, "사용 중인 이름입니다.")
            if not updated.rowcount:
                raise ApiError(409, "이미 가입한 계정입니다.")
        else:
            account = db.execute("SELECT id,password FROM users WHERE name=? AND password IS NOT NULL",(name,)).fetchone()
            salt, expected = account["password"].split(":") if account else ("00"*16,"00"*64)
            if not hmac.compare_digest(password_hash(password,salt),expected) or not account:
                raise ApiError(401, "이름 또는 비밀번호를 확인해 주세요.")
            uid=account["id"]
        session(db,env,headers,uid)
    elif path=="logout":
        db.execute("DELETE FROM sessions WHERE token=?", (digest(cookie_token(env)),))
        headers.append(("Set-Cookie", f"{COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"))
    elif path=="goal":
        course=field(data,"course",1,12)
        if course not in COURSES:
            raise ApiError(400,"학습 목표를 확인해 주세요.")
        db.execute("INSERT OR REPLACE INTO goals VALUES(?,?)",(uid,course))
    elif path=="week":
        course=course_for(db,uid)
        if data.get("course")!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        week=idx(data,"week",len(course_material(db,course)["weeks"]))
        note=field(data,"note",0,6000,False)
        old=db.execute("SELECT note,done FROM week_notes WHERE user=? AND course=? AND week=?",(uid,course,week)).fetchone()
        if "done" in data and type(data["done"]) is not bool:
            raise ApiError(400,"완료 상태를 확인해 주세요.")
        done=(data["done"] if "done" in data else bool(old["done"]) if old else False) and len(note.strip())>=30
        db.execute("INSERT OR REPLACE INTO week_notes VALUES(?,?,?,?,?)",(uid,course,week,note,int(done)))
        if old and old["note"]!=note:
            db.execute("UPDATE week_reviews SET status='draft',updated=? WHERE user=? AND course=? AND week=? AND status!='draft'",(int(time.time()),uid,course,week))
            db.execute("DELETE FROM week_checks WHERE user=? AND course=? AND week=?",(uid,course,week))
        result["done"]=done
    elif path=="week-check":
        course=course_for(db,uid)
        if data.get("course")!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        week=idx(data,"week",len(course_material(db,course)["weeks"]))
        if any(data.get(key) is not True for key in ("result","failure","reproduced")):
            raise ApiError(400,"결과물·실패 사례·재현 결과를 각각 확인해 주세요.")
        row=db.execute("SELECT note FROM week_notes WHERE user=? AND course=? AND week=?",(uid,course,week)).fetchone()
        if not row or len(row["note"].strip())<80:
            raise ApiError(400,"실행 입력·결과·실패 사례를 80자 이상 기록해 주세요.")
        db.execute("UPDATE week_notes SET done=1 WHERE user=? AND course=? AND week=?",(uid,course,week))
        db.execute("INSERT OR REPLACE INTO week_checks VALUES(?,?,?,?)",(uid,course,week,int(time.time())))
    elif path=="week-submit":
        if user["password"] is None:
            raise ApiError(403,"계정을 만든 뒤 검토를 요청할 수 있습니다.")
        course=course_for(db,uid)
        if data.get("course")!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        week=idx(data,"week",len(course_material(db,course)["weeks"]))
        row=db.execute("SELECT note,done FROM week_notes WHERE user=? AND course=? AND week=?",(uid,course,week)).fetchone()
        if not row or len(row["note"].strip())<80:
            raise ApiError(400,"결과·실패 사례·검증 내용을 80자 이상 기록해 주세요.")
        old=db.execute("SELECT status FROM week_reviews WHERE user=? AND course=? AND week=?",(uid,course,week)).fetchone()
        if old and old["status"] in ("submitted","approved"):
            raise ApiError(409,"이미 검토 중이거나 승인된 과제입니다.")
        db.execute("UPDATE week_notes SET done=1 WHERE user=? AND course=? AND week=?",(uid,course,week))
        db.execute("""INSERT INTO week_reviews(user,course,week,status,feedback,reviewer,updated)
          VALUES(?,?,?,'submitted','',NULL,?) ON CONFLICT(user,course,week)
          DO UPDATE SET status='submitted',feedback='',reviewer=NULL,updated=excluded.updated""",
                   (uid,course,week,int(time.time())))
    elif path=="week-review":
        if not user["admin"]:
            raise ApiError(403,"관리자 권한이 필요합니다.")
        learner=idx(data,"user",2**63-1)
        course=field(data,"course",1,12)
        if course not in COURSES:
            raise ApiError(400,"과정을 확인해 주세요.")
        week=idx(data,"week",len(course_material(db,course)["weeks"]))
        decision=data.get("status")
        if decision not in ("approved","needs_revision"):
            raise ApiError(400,"검토 결정을 확인해 주세요.")
        feedback=field(data,"feedback",15,2000)
        updated=db.execute("""UPDATE week_reviews SET status=?,feedback=?,reviewer=?,updated=?
          WHERE user=? AND course=? AND week=? AND status='submitted'""",
                           (decision,feedback,uid,int(time.time()),learner,course,week)).rowcount
        if not updated:
            raise ApiError(409,"대기 중인 제출물이 없습니다. 목록을 새로 확인해 주세요.")
    elif path=="week-mentor":
        course=course_for(db,uid)
        if data.get("course")!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        week=idx(data,"week",len(course_material(db,course)["weeks"]))
        result.update(week_mentor(db,user,course,week,field(data,"message",1,1500)))
    elif path=="code":
        course=course_for(db,uid)
        if data.get("course")!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        day=idx(data,"day",len(course_material(db,course)["lessons"]))
        db.execute("INSERT OR REPLACE INTO code_drafts VALUES(?,?,?,?)",(uid,course,day,field(data,"code",0,6000,False)))
    elif path=="evidence":
        course=course_for(db,uid)
        if data.get("course")!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        day=idx(data,"day",len(course_material(db,course)["lessons"]))
        db.execute("INSERT OR REPLACE INTO evidence VALUES(?,?,?,?)",(uid,course,day,field(data,"body",0,4000,False)))
    elif path=="notebook":
        course=course_for(db,uid)
        if data.get("course")!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        db.execute("INSERT OR REPLACE INTO notebooks VALUES(?,?,?)",(uid,course,field(data,"draft",0,3000,False)))
    elif path=="profile":
        db.execute("UPDATE users SET track=? WHERE id=?", (field(data,"track",1,48),uid))
    elif path=="post":
        if user["password"] is None:
            raise ApiError(403,"계정을 만든 뒤 글을 공유할 수 있습니다.")
        body=field(data,"body",1,1800)
        rate(db, "post:"+str(uid), 20,3600)
        db.execute("INSERT INTO posts(user,body) VALUES(?,?)",(uid,body))
    elif path in ("content","progress","mentor"):
        course=course_for(db,uid)
        if data.get("course",course)!=course:
            raise ApiError(409,"현재 과정이 바뀌었습니다. 새로고침해 주세요.")
        lessons=course_material(db,course)["lessons"]
        day=idx(data,"day",len(lessons))
        lesson=lessons[day]
        local_day=day
        day+=COURSES[course]
        if path=="content":
            if not user["admin"]:
                raise ApiError(403, "관리자 권한이 필요합니다.")
            db.execute("INSERT OR REPLACE INTO content VALUES(?,?,?)",
                       (day,field(data,"title",1,120),field(data,"concept",1,3000)))
        elif path=="mentor":
            result.update(mentor(db,user,lesson,day,field(data,"message",1,1800)))
        else:
            setting=idx(data,"setting",len(lesson["lab"]["values"])) if "setting" in data else None
            choice=idx(data,"choice",len(lesson["options"])) if "choice" in data else None
            db.execute("""INSERT INTO progress(user,day,setting,choice) VALUES(?,?,?,?)
              ON CONFLICT(user,day) DO UPDATE SET setting=COALESCE(excluded.setting,progress.setting),
              choice=COALESCE(excluded.choice,progress.choice)""",(uid,day,setting,choice))
            row=db.execute("SELECT choice,setting,done FROM progress WHERE user=? AND day=?",(uid,day)).fetchone()
            correct=None
            done=bool(row["done"])
            if data.get("submit") is True:
                if row["choice"] is None:
                    raise ApiError(400,"먼저 답을 선택해 주세요.")
                correct=(row["choice"]==lesson["answer"])
                done=done or correct
                db.execute("UPDATE progress SET done=? WHERE user=? AND day=?",(int(done),uid,day))
            db.execute("INSERT OR REPLACE INTO bookmarks VALUES(?,?,?)",(uid,course,local_day))
            xp=db.execute("SELECT SUM(done)*? FROM progress WHERE user=?",(XP,uid)).fetchone()[0]
            result.update(correct=correct,done=done,xp=xp)
    else:
        raise ApiError(404,"찾을 수 없습니다.")
    return result


def application(env, start_response):
    path=env.get("PATH_INFO","/")
    method=env["REQUEST_METHOD"]
    headers=[("X-Content-Type-Options","nosniff"),("Referrer-Policy","same-origin"),
             ("X-Frame-Options","DENY"),("Cache-Control","no-store")]
    if os.getenv("DEVLAB_HTTPS") == "1":
        headers.append(("Strict-Transport-Security","max-age=31536000"))
    status=200
    mime="application/json; charset=utf-8"
    try:
        if path.startswith("/api/"):
            action=path[5:]
            if action not in ("state","goal","notebook","evidence","code","week","week-check","week-submit","week-review","week-mentor","register","login","logout","profile","post","content","progress","mentor"):
                raise ApiError(404,"찾을 수 없습니다.")
            if method!=("GET" if action=="state" else "POST"):
                raise ApiError(405,"허용되지 않는 요청입니다.")
            data={}
            if method=="POST":
                origin=env.get("HTTP_ORIGIN")
                if env.get("HTTP_SEC_FETCH_SITE")=="cross-site" or (origin and urlsplit(origin).netloc!=env.get("HTTP_HOST")):
                    raise ApiError(403,"요청 출처를 확인해 주세요.")
                if env.get("CONTENT_TYPE","").split(";")[0].strip()!="application/json":
                    raise ApiError(415,"JSON 요청이 필요합니다.")
                length=int(env.get("CONTENT_LENGTH") or "0")
                if not 0<length<=32768:
                    raise ApiError(413,"요청 크기를 확인해 주세요.")
                data=json.loads(env["wsgi.input"].read(length))
                if not isinstance(data,dict):
                    raise ApiError(400,"입력값을 확인해 주세요.")
            with closing(connect()) as db, db:
                value=handle_api(db,action,data,env,headers)
            body=json.dumps(value,ensure_ascii=False).encode()
        elif path.startswith("/books/"):
            if method not in ("GET", "HEAD") or path[7:] not in BOOKS:
                raise ApiError(404,"찾을 수 없습니다.")
            body=(ROOT / "coursebooks" / BOOKS[path[7:]]).read_bytes()
            mime="text/markdown; charset=utf-8"
            headers.append(("Content-Disposition",f'attachment; filename="DEV-LAB-{path[7:]}-24-weeks.md"'))
        elif path.startswith("/kits/"):
            if method not in ("GET", "HEAD") or path[6:] not in KITS:
                raise ApiError(404,"찾을 수 없습니다.")
            folder=ROOT / "practice_kits" / KITS[path[6:]]
            course=path[6:]
            lab_name="Professional.java" if course=="professional" else "web.js" if course=="web" else f"{course}.py"
            with io.BytesIO() as archive:
                with ZipFile(archive,"w",ZIP_DEFLATED) as bundle:
                    for file in sorted(folder.iterdir()):
                        if file.is_file() and file.suffix not in (".sqlite3", ".pyc"):
                            bundle.write(file, f"{folder.name}/{file.name}")
                    bundle.write(ROOT/"week_labs"/"README.md","week_labs/README.md")
                    bundle.write(ROOT/"week_labs"/lab_name,f"week_labs/{lab_name}")
                    if lab_name.endswith(".py"):
                        bundle.write(ROOT/"week_labs"/"__init__.py","week_labs/__init__.py")
                    bundle.write(ROOT/"coursebooks"/BOOKS[course],f"coursebooks/{BOOKS[course]}")
                body=archive.getvalue()
            mime="application/zip"
            headers.append(("Content-Disposition",f'attachment; filename="DEV-LAB-{path[6:]}-kit.zip"'))
        elif path.startswith("/labs/"):
            if method not in ("GET", "HEAD") or path[6:] not in COURSES:
                raise ApiError(404,"찾을 수 없습니다.")
            course=path[6:]
            filename="Professional.java" if course=="professional" else "web.js" if course=="web" else f"{course}.py"
            with io.BytesIO() as archive:
                with ZipFile(archive,"w",ZIP_DEFLATED) as bundle:
                    bundle.write(ROOT/"week_labs"/"README.md","week_labs/README.md")
                    bundle.write(ROOT/"week_labs"/filename,f"week_labs/{filename}")
                    if filename.endswith(".py"):
                        bundle.write(ROOT/"week_labs"/"__init__.py","week_labs/__init__.py")
                    bundle.write(ROOT/"coursebooks"/BOOKS[course],f"coursebooks/{BOOKS[course]}")
                body=archive.getvalue()
            mime="application/zip"
            headers.append(("Content-Disposition",f'attachment; filename="DEV-LAB-{course}-weekly-labs.zip"'))
        else:
            static={"/":("index.html","text/html"),"/index.html":("index.html","text/html"),
                    "/app.js":("app.js","text/javascript"),"/style.css":("style.css","text/css"),
                    "/personal":("personal/index.html","text/html"),
                    "/personal/courses.json":("personal/courses.json","application/json"),
                    "/personal/personal.css":("personal/personal.css","text/css"),
                    "/personal/personal.js":("personal/personal.js","text/javascript")}
            if path not in static or method not in ("HEAD","GET"):
                raise ApiError(404,"찾을 수 없습니다.")
            name,mime=static[path]
            body=(ROOT/name).read_bytes()
            mime+="; charset=utf-8"
    except (ValueError,UnicodeDecodeError):
        status,body=400,b'{"error":"Invalid request"}'
    except ApiError as e:
        status,body=e.status,json.dumps({"error":e.message},ensure_ascii=False).encode()
    except Exception:
        logging.exception("Request failed")
        status,body=500,b'{"error":"Service temporarily unavailable"}'
    start_response(f"{status} {HTTPStatus(status).phrase}",headers+[("Content-Type",mime),("Content-Length",str(len(body)))])
    return [] if method=="HEAD" else [body]


initialize()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["serve","admin"],nargs="?",default="serve")
    parser.add_argument("name",nargs="?")
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=8000)
    args=parser.parse_args()
    if args.action=="admin":
        with closing(connect()) as db, db:
            if not db.execute("UPDATE users SET admin=1 WHERE name=? AND password IS NOT NULL",(args.name,)).rowcount:
                parser.error("Existing registered username required.")
    else:
        with make_server(args.host,args.port,application) as server:
            print(f"DEV LAB http://{args.host}:{args.port}",flush=True)
            server.serve_forever()
