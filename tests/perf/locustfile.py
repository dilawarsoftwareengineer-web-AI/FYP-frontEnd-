"""Load test for the SRS pilot target (100 concurrent sessions, 95% of pages < 3s).

Run (against a NON-production stack only):
  pip install locust
  VB_EMAIL=investor@example.com VB_PASSWORD=... locust -f tests/perf/locustfile.py \
      --host https://localhost -u 100 -r 10 -t 5m --headless --html tests/perf/report.html
Results are only valid when actually executed; nothing here asserts a pass.
"""
import os

from locust import HttpUser, between, task

EMAIL = os.getenv("VB_EMAIL")
PASSWORD = os.getenv("VB_PASSWORD")


class InvestorUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.client.verify = os.getenv("VB_VERIFY_TLS", "0") == "1"
        self.authed = False
        if EMAIL and PASSWORD:
            r = self.client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD}, name="auth:login")
            self.authed = r.status_code == 200
            csrf = self.client.cookies.get("vb_csrf")
            if csrf:
                self.client.headers["X-CSRF-Token"] = csrf

    @task(3)
    def landing(self):
        self.client.get("/", name="page:/")

    @task(2)
    def health(self):
        self.client.get("/api/health", name="api:health")

    @task(4)
    def search(self):
        self.client.get("/api/search/businesses?page=1&size=20", name="api:search")

    @task(2)
    def recommendations(self):
        if self.authed:
            self.client.get("/api/recommendations?page=1&size=10", name="api:recommendations")

    @task(1)
    def notifications(self):
        if self.authed:
            self.client.get("/api/notifications?page=1&size=20", name="api:notifications")
