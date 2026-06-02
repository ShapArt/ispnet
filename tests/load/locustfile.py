from locust import HttpUser, task, between


class ISPNetUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.client.get("/api/public/tariffs")
        response = self.client.post("/api/auth/login", json={
            "email": "operator@isp.local",
            "password": "operator",
        })
        if response.status_code == 200:
            self.token = response.json()["access_token"]
        else:
            self.token = None

    @property
    def headers(self):
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    @task(4)
    def public_tariffs(self):
        self.client.get("/api/public/tariffs")

    @task(2)
    def dashboard(self):
        self.client.get("/api/reports/dashboard", headers=self.headers)

    @task(2)
    def customers(self):
        self.client.get("/api/customers?limit=20", headers=self.headers)

    @task(1)
    def create_public_lead(self):
        self.client.post("/api/public/leads", json={
            "full_name": "Нагрузочный пользователь",
            "phone": "+7 999 000-00-01",
            "address": "Москва, тестовая нагрузка",
            "tariff_code": "HOME_700",
            "source": "locust",
        })
