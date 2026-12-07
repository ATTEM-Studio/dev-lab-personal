"""Offline acceptance checks using disposable learners and a temporary SQLite DB."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from http.cookies import SimpleCookie
from pathlib import Path
from zipfile import ZipFile
from wsgiref.util import setup_testing_defaults

ROOT = Path(__file__).resolve().parent
TEMP = tempfile.TemporaryDirectory()
os.environ["DEVLAB_DB"] = str(Path(TEMP.name) / "qa.sqlite3")
os.environ["DEVLAB_AI_ENABLED"] = "0"
from server import application

class Browser:
    def __init__(self):
        self.cookies = SimpleCookie()

    def call(self, path="state", data=None, origin="http://localhost"):
        env = {}
        setup_testing_defaults(env)
        raw = json.dumps(data, ensure_ascii=False).encode() if data is not None else b""
        env.update(PATH_INFO="/api/" + path, REQUEST_METHOD="POST" if data is not None else "GET",
                   CONTENT_TYPE="application/json", CONTENT_LENGTH=str(len(raw)), HTTP_HOST="localhost",
                   HTTP_ORIGIN=origin, HTTP_COOKIE="; ".join(k + "=" + v.value for k,v in self.cookies.items()))
        env["wsgi.input"] = io.BytesIO(raw)
        response = []
        def start(status, headers, exc_info=None):
            response.append(int(status[:3]))
            for name, value in headers:
                if name.lower() == "set-cookie":
                    self.cookies.load(value)
        result = b"".join(application(env,start))
        return response[0], json.loads(result)

    def ok(self, path="state", data=None):
        status, body = self.call(path, data)
        assert status < 300, (path, status, body)
        return body

class Acceptance(unittest.TestCase):
    def test_self_check_without_admin_or_account(self):
        learner, other = Browser(), Browser()
        learner.ok(); other.ok()
        learner.ok("goal",{"course":"ai"})
        other.ok("goal",{"course":"ai"})
        task={"course":"ai","week":7,"result":True,"failure":True,"reproduced":True}
        self.assertEqual(learner.call("week-check",task)[0],400)
        note="검색 결과에서 정답 문단 ID가 상위 세 개에 있는지 확인했습니다. 실패 질문은 입력과 실제 순위를 남기고, 청킹 규칙 수정 뒤 같은 질문으로 재실행해 결과를 비교했습니다."
        learner.ok("week",{"course":"ai","week":7,"note":note,"done":False})
        self.assertEqual(learner.call("week-check",{**task,"failure":False})[0],400)
        self.assertEqual(learner.call("week-check",{**task,"result":1})[0],400)
        learner.ok("week-check",task)
        self.assertIn("7",learner.ok()["weekChecks"])
        self.assertTrue(learner.ok()["weekNotes"]["7"]["done"])
        self.assertEqual(other.ok()["weekChecks"],{})
        learner.ok("week",{"course":"ai","week":7,"note":note+" 재시험","done":True})
        self.assertEqual(learner.ok()["weekChecks"],{})
        self.assertEqual(other.ok()["weekChecks"],{})
        learner.ok("week-check",task)
        learner.ok("register",{"name":"QAselfcheck","password":"selfcheck-pass-123"})
        self.assertIn("7",learner.ok()["weekChecks"])

    def test_downloadable_practice_kits(self):
        for course,folder in (("web","web-portfolio"),("auto","python-automation"),
                              ("ops","service-ops"),("cafe","cafe-orders"),
                              ("professional","java-orders"),("ai","python-ai")):
            env={};setup_testing_defaults(env)
            env.update(PATH_INFO="/kits/"+course,REQUEST_METHOD="GET")
            result=[]
            body=b"".join(application(env,lambda status,headers,exc=None:result.append((status,dict(headers)))))
            self.assertTrue(result[0][0].startswith("200"),course)
            self.assertEqual(result[0][1]["Content-Type"],"application/zip")
            with ZipFile(io.BytesIO(body)) as archive:
                self.assertIn(folder+"/README.md",archive.namelist())
                self.assertIn("week_labs/README.md",archive.namelist())
                self.assertTrue(any(x.startswith("coursebooks/") and x.endswith(".md") for x in archive.namelist()))
            env["PATH_INFO"]="/labs/"+course
            result=[]
            labs=b"".join(application(env,lambda status,headers,exc=None:result.append(status)))
            self.assertTrue(result[0].startswith("200"))
            with ZipFile(io.BytesIO(labs)) as archive:
                self.assertTrue(any(x.startswith("week_labs/") and x.endswith((".py",".js",".java")) for x in archive.namelist()))
            env["PATH_INFO"]="/books/"+course
            result=[]
            book=b"".join(application(env,lambda status,headers,exc=None:result.append(status)))
            self.assertTrue(result[0].startswith("200"))
            self.assertEqual(book.decode("utf-8").count("\n## ")-1,24)
            self.assertEqual(book.decode("utf-8").count("### 실행 가능한 주차 코드"),24)

    def test_mentor_provider_and_fallback(self):
        client = Browser()
        client.ok()
        client.ok("register",{"name":"QAmentor","password":"mentor-pass-123"})
        client.ok("progress",{"day":0,"setting":2})
        payload = json.dumps({"output":[{"content":[{"type":"output_text","text":"저장이 끝난 뒤 주문 수를 확인하세요."}]}]}).encode()
        with patch.dict(os.environ, DEVLAB_AI_ENABLED="1", OPENAI_API_KEY="test-only", OPENAI_MODEL="test-only"):
            with patch("server.urlopen",return_value=io.BytesIO(payload)) as send:
                result=client.ok("mentor",{"day":0,"message":"어디서 저장되나요?"})
                self.assertEqual(result["mode"],"ai")
                request=send.call_args.args[0]
                body=json.loads(request.data)
                self.assertFalse(body["store"])
                self.assertIn("저장 완료",body["input"])
            with patch("server.urlopen",side_effect=TimeoutError()):
                self.assertEqual(client.ok("mentor",{"day":0,"message":"힌트"})["mode"],"fallback")
        client.ok("goal",{"course":"ai"})
        hint=client.ok("week-mentor",{"course":"ai","week":7,"message":"검색 결과가 왜 틀리나요?"})
        self.assertEqual(hint["mode"],"lesson")
        self.assertIn("검색",hint["reply"])
        with patch.dict(os.environ, DEVLAB_AI_ENABLED="1", OPENAI_API_KEY="test-only", OPENAI_MODEL="test-only"):
            with patch("server.urlopen",return_value=io.BytesIO(payload)) as send:
                result=client.ok("week-mentor",{"course":"ai","week":7,"message":"정답 문단이 안 나옵니다."})
                self.assertEqual(result["mode"],"ai")
                body=json.loads(send.call_args.args[0].data)
                self.assertFalse(body["store"])
                self.assertIn("임베딩",body["input"])

    def test_concurrent_completions(self):
        learner=Browser()
        learner.ok()
        answer=json.loads((ROOT/"curriculum.json").read_text(encoding="utf-8"))[0]["answer"]
        with ThreadPoolExecutor(max_workers=5) as pool:
            calls=list(pool.map(lambda _: learner.call("progress",{"day":0,"choice":answer,"submit":True}),range(5)))
        self.assertTrue(all(code==200 for code,_ in calls))
        self.assertEqual(learner.ok()["user"]["xp"],100)

    def test_all_courses_and_saved_projects(self):
        first,other=Browser(),Browser()
        self.assertFalse(first.ok()["chosen"])
        other.ok()
        titles=set()
        for course in ("web","auto","ops","cafe","professional","ai"):
            first.ok("goal",{"course":course})
            state=first.ok()
            titles.add(state["lessons"][0]["title"])
            self.assertEqual(state["finalProject"]["course"], course)
            self.assertEqual(len(state["finalProject"]["milestones"]), 24)
            self.assertEqual(len(state["finalProject"]["phases"]), 4)
            self.assertEqual(len(state["weeks"]),24)
            self.assertEqual(len(state["knowledge"]),12)
            self.assertTrue(all(w.get("lesson",{}).get("task") and w["lesson"].get("check") for w in state["weeks"]))
            for week in state["weeks"]:
                chapter=week["lesson"]
                self.assertGreaterEqual(len(chapter["body"]),60)
                self.assertGreaterEqual(len(chapter["walkthrough"]),3)
                self.assertTrue(chapter["pitfall"] and chapter["mastery"] and chapter["deliverable"])
            self.assertEqual(state["progress"],{})
            lessons=json.loads((ROOT/("curriculum.json" if course=="cafe" else course+".json")).read_text(encoding="utf-8"))
            if isinstance(lessons,dict):
                lessons=lessons["lessons"]
            self.assertEqual(len(lessons),14)
            for day,lesson in enumerate(lessons):
                self.assertEqual(len(lesson["lab"]["values"]),len(lesson["lab"]["outputs"]))
                first.ok("progress",{"course":course,"day":day,"setting":1,"choice":lesson["answer"],"submit":True})
            first.ok("notebook",{"course":course,"draft":course+" 초안"})
            first.ok("evidence",{"course":course,"day":0,"body":course+" 실습 결과"})
            first.ok("code",{"course":course,"day":0,"code":"function solution(input){return input}"})
            first.ok("week",{"course":course,"week":2,"note":course+" 주차 실습에서 입력, 실제 결과와 실패 원인을 각각 비교해 기록했습니다.","done":True})
        self.assertEqual(len(titles),4)
        for course in ("web","auto","ops","cafe","professional","ai"):
            first.ok("goal",{"course":course})
            state=first.ok()
            self.assertEqual(state["draft"],course+" 초안")
            self.assertEqual(state["evidence"]["0"],course+" 실습 결과")
            self.assertEqual(state["codeDrafts"]["0"],"function solution(input){return input}")
            self.assertEqual(state["user"]["xp"],8400)
            self.assertEqual(state["resumeDay"],13)
            self.assertTrue(state["weekNotes"]["2"]["done"])
            self.assertIn(course,state["weekNotes"]["2"]["note"])
            self.assertEqual(len(state["progress"]),14)
            other.ok("goal",{"course":course})
            self.assertIsNone(other.ok()["draft"])
            self.assertEqual(other.ok()["evidence"],{})
            self.assertEqual(other.ok()["codeDrafts"],{})
            self.assertEqual(other.ok()["weekNotes"],{})
            self.assertEqual(other.ok()["progress"],{})

    def test_full_learning_journey(self):
        a, b = Browser(), Browser()
        state = a.ok()
        b.ok()
        self.assertEqual(len(state["lessons"]),14)
        self.assertEqual(len(state["weeks"]),24)
        self.assertNotIn("answer",state["lessons"][0])
        answers = [row["answer"] for row in json.loads((ROOT / "curriculum.json").read_text(encoding="utf-8"))]
        a.ok("progress", {"day":0,"setting":2})
        self.assertEqual(a.ok()["progress"]["0"]["setting"], 2)
        self.assertFalse(b.ok()["progress"].get("0",{}).get("setting"))
        a.ok("register", {"name":"QAalpha","password":"Demo-Pass-789101"})
        b.ok("register", {"name":"QAbeta","password":"Demo-Pass-321012"})
        self.assertEqual(a.ok()["progress"]["0"]["setting"], 2)
        a.ok("progress", {"day":0,"choice":(answers[0]+1)%3,"submit":True})
        self.assertFalse(a.ok()["progress"]["0"]["done"])
        for day, answer in enumerate(answers):
            a.ok("progress", {"day":day,"setting":2,"choice":answer,"submit":True})
            self.assertTrue(a.ok()["progress"][str(day)]["done"])
        earned = a.ok()["user"]["xp"]
        self.assertGreater(earned,0)
        a.ok("progress", {"day":0,"choice":answers[0],"submit":True})
        self.assertEqual(a.ok()["user"]["xp"], earned)
        self.assertEqual(b.ok()["user"]["xp"],0)
        a.ok("post", {"body":"주문 저장의 순서를 확인했습니다."})
        self.assertTrue(any(p["name"]=="QAalpha" for p in b.ok()["posts"]))
        self.assertTrue(any(p["xp"]==earned for p in b.ok()["ranking"]))
        self.assertTrue(a.ok("mentor",{"day":1,"message":"수량을 바꾸면 왜 달라져요?"})["reply"])
        edit = {"day":0,"title":"검증용 수업","concept":"가입한 학습자가 여는 수업입니다."}
        self.assertEqual(b.call("content",edit)[0],403)
        self.assertGreaterEqual(b.call("post",{"body":"origin check"},"https://example.org")[0],400)
        subprocess.run([sys.executable,str(ROOT/"server.py"),"admin","QAalpha"],check=True)
        a.ok("content",edit)
        self.assertEqual(b.ok()["lessons"][0]["title"],edit["title"])
        a.ok("logout",{})
        a.ok()
        self.assertGreaterEqual(a.call("login",{"name":"QAalpha","password":"incorrect-pass"})[0],400)
        a.ok("login",{"name":"QAalpha","password":"Demo-Pass-789101"})
        self.assertEqual(a.ok()["user"]["xp"], earned)
        self.assertTrue(a.ok()["progress"]["13"]["done"])
        print("PASS · 14 lesson assessments, 24 weeks, guest autosave, account upgrade, isolation, login, ranking, community, mentor, admin, origin checks")

    def test_week_review_lifecycle_and_access(self):
        learner, outsider, administrator = Browser(), Browser(), Browser()
        learner.ok(); outsider.ok(); administrator.ok()
        learner.ok("goal",{"course":"ai"})
        self.assertEqual(learner.call("week-submit",{"course":"ai","week":7})[0],403)
        learner.ok("register",{"name":"QAreviewLearner","password":"Review-pass-123"})
        outsider.ok("register",{"name":"QAreviewOther","password":"Review-pass-456"})
        administrator.ok("register",{"name":"QAreviewAdmin","password":"Review-pass-789"})
        subprocess.run([sys.executable,str(ROOT/"server.py"),"admin","QAreviewAdmin"],check=True)
        short=learner.ok("week",{"course":"ai","week":7,"note":"한 줄","done":True})
        self.assertFalse(short["done"])
        self.assertEqual(learner.call("week-submit",{"course":"ai","week":7})[0],400)
        note="검색 결과에서 정답 문단 ID가 상위 3개에 있는지 10개 질문으로 확인했습니다. 빠진 질문 2개는 표현이 달라 검색하지 못해 원인과 수정 후 결과를 기록했습니다."
        learner.ok("week",{"course":"ai","week":7,"note":note,"done":False})
        self.assertEqual(outsider.call("week-review",{"user":1,"course":"ai","week":7,"status":"approved","feedback":"검토 근거를 기록했습니다."})[0],403)
        learner.ok("week-submit",{"course":"ai","week":7})
        self.assertTrue(learner.ok()["weekNotes"]["7"]["done"])
        self.assertEqual(learner.ok()["weekReviews"]["7"]["status"],"submitted")
        self.assertEqual(outsider.ok()["weekReviews"],{})
        queue=administrator.ok()["reviewQueue"]
        self.assertEqual(len(queue),1)
        self.assertEqual(queue[0]["note"],note)
        self.assertTrue(queue[0]["mastery"])
        self.assertEqual(administrator.call("week-review",{"user":queue[0]["user"],"course":"ai","week":7,"status":"approved","feedback":"짧음"})[0],400)
        administrator.ok("week-review",{"user":queue[0]["user"],"course":"ai","week":7,"status":"needs_revision","feedback":"실패한 질문 두 개의 입력과 검색 순위를 추가해 주세요."})
        self.assertEqual(learner.ok()["weekReviews"]["7"]["status"],"needs_revision")
        self.assertIn("검색 순위",learner.ok()["weekReviews"]["7"]["feedback"])
        revised=note+" 실패한 질문의 원문과 상위 검색 문단 ID를 비교해 청킹 규칙을 수정했습니다."
        learner.ok("week",{"course":"ai","week":7,"note":revised,"done":True})
        self.assertEqual(learner.ok()["weekReviews"]["7"]["status"],"draft")
        learner.ok("week-submit",{"course":"ai","week":7})
        administrator.ok("week-review",{"user":queue[0]["user"],"course":"ai","week":7,"status":"approved","feedback":"실패 사례와 수정 후 검색 순위가 비교되어 기준을 충족합니다."})
        self.assertEqual(learner.ok()["weekReviews"]["7"]["status"],"approved")
        learner.ok("week",{"course":"ai","week":7,"note":revised+" 재수정","done":True})
        self.assertEqual(learner.ok()["weekReviews"]["7"]["status"],"draft")

if __name__ == "__main__":
    unittest.main()
