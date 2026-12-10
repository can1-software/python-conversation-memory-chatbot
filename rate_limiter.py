import os  # Ortam değişkenlerini okur.
import time  # Geçen süreyi ölçer.
import math  # Bekleme süresini yukarı yuvarlar.
from collections import deque  # İstekleri sırayla saklar.
from threading import Lock  # Eş zamanlı sayaç güncellemelerini korur.


class RateLimiter:

    def __init__(self):

        self.minute_limit = int(
            os.getenv("CHAT_RATE_PER_MINUTE", "5")
        )  # Ziyaretçinin dakikalık limiti.

        self.daily_limit = int(
            os.getenv("CHAT_RATE_PER_DAY", "15")
        )  # Ziyaretçinin 24 saatlik limiti.

        self.global_daily_limit = int(
            os.getenv("CHAT_GLOBAL_PER_DAY", "100")
        )  # Uygulamanın toplam 24 saatlik limiti.

        if min(self.minute_limit, self.daily_limit, self.global_daily_limit) < 1:
            raise ValueError("Rate limits must be positive")

        self.requests = deque()  # Kabul edilen istekleri saklar.

        self.lock = Lock()  # Sayaç işlemlerini korur.

    def check(self, owner_id: str):

        with self.lock:

            now = time.monotonic()  # Geçen süreyi ölçmek için zaman değerini alır.

            while self.requests and now - self.requests[0][0] >= 86400:
                self.requests.popleft()  # 24 saati geçen istekleri kaldırır.

            visitor_requests = [
                timestamp
                for timestamp, visitor in self.requests
                if visitor == owner_id
            ]  # Ziyaretçinin son 24 saatlik isteklerini bulur.

            recent_requests = [
                timestamp
                for timestamp in visitor_requests
                if now - timestamp < 60
            ]  # Son 60 saniyedeki isteklerini bulur.

            if len(self.requests) >= self.global_daily_limit:

                retry_after = 86400 - (now - self.requests[0][0])

                return math.ceil(retry_after)  # Genel limit aşıldı.

            if len(visitor_requests) >= self.daily_limit:

                retry_after = 86400 - (now - visitor_requests[0])

                return math.ceil(retry_after)  # Ziyaretçinin günlük limiti aşıldı.

            if len(recent_requests) >= self.minute_limit:

                retry_after = 60 - (now - recent_requests[0])

                return math.ceil(retry_after)  # Dakikalık limit aşıldı.

            self.requests.append(
                (now, owner_id)
            )  # Kabul edilen isteği kaydeder.

            return None  # İsteğe izin verir.