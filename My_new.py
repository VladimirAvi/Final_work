import json
import os
import tempfile
from typing import Dict, Any, Optional

import requests


class IpifyClient:
    """Клиент для получения текущего IP-адреса через сервис ipify."""

    BASE_URL = "https://api.ipify.org"

    def get_current_ip(self) -> str:
        """Возвращает текущий публичный IP-адрес пользователя."""
        response = requests.get(f"{self.BASE_URL}?format=json", timeout=10)
        response.raise_for_status()
        return response.json()["ip"]


class IpInfoClient:
    """Клиент для получения геоинформации по IP через сервис ipinfo."""

    BASE_URL = "https://ipinfo.io"

    def get_geo_info(self, ip_address: str) -> Dict[str, Any]:
        """Возвращает словарь с геоданными для указанного IP."""
        response = requests.get(f"{self.BASE_URL}/{ip_address}/geo", timeout=10)
        response.raise_for_status()
        return response.json()


class YandexDiskClient:
    """Клиент для работы с REST API Яндекс.Диска."""

    BASE_URL = "https://cloud-api.yandex.net/v1/disk"

    def __init__(self, token: str):
        self.token = token
        self.headers = {"Authorization": f"OAuth {self.token}"}

    def create_folder(self, folder_path: str) -> None:
        """Создает папку на Яндекс.Диске, если её нет."""
        url = f"{self.BASE_URL}/resources"
        params = {"path": folder_path}
        response = requests.put(url, headers=self.headers, params=params, timeout=10)

        # 409 означает, что папка уже существует — это не ошибка для нашей задачи
        if response.status_code not in (201, 409):
            response.raise_for_status()

    def upload_file(self, local_file_path: str, remote_path: str) -> None:
        """Загружает локальный файл на Яндекс.Диск по указанному пути."""
        # Шаг 1: Получаем URL для загрузки
        upload_url_endpoint = f"{self.BASE_URL}/resources/upload"
        params = {"path": remote_path, "overwrite": "true"}
        response = requests.get(
            upload_url_endpoint, headers=self.headers, params=params, timeout=10
        )
        response.raise_for_status()
        upload_url = response.json()["href"]

        # Шаг 2: Загружаем файл по полученному URL
        with open(local_file_path, "rb") as f:
            upload_response = requests.put(upload_url, data=f, timeout=30)
            upload_response.raise_for_status()


def main() -> None:
    # Токен должен быть получен с Полигона Яндекс.Диска и храниться в переменной окружения
    yandex_token = os.getenv("YANDEX_DISK_TOKEN")
    if not yandex_token:
        raise ValueError("Не задана переменная окружения YANDEX_DISK_TOKEN")

    # 1. Получаем IP
    ip_client = IpifyClient()
    current_ip = ip_client.get_current_ip()
    print(f"Текущий IP: {current_ip}")

    # 2. Получаем геоданные
    geo_client = IpInfoClient()
    geo_data = geo_client.get_geo_info(current_ip)
    print(f"Геоданные: {geo_data}")

    # 3. Сохраняем во временный JSON-файл (автоматически удалится после загрузки)
    json_filename = "ip_info.json"
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", delete=False, encoding="utf-8"
    ) as tmp_file:
        json.dump(geo_data, tmp_file, ensure_ascii=False, indent=2)
        temp_file_path = tmp_file.name

    try:
        # 4. Работа с Яндекс.Диском
        disk_client = YandexDiskClient(token=yandex_token)
        remote_folder = "/IpDetector"
        remote_file_path = f"{remote_folder}/{json_filename}"

        print(f"Создание папки {remote_folder}...")
        disk_client.create_folder(remote_folder)

        print(f"Загрузка файла в {remote_file_path}...")
        disk_client.upload_file(temp_file_path, remote_file_path)
        print("Файл успешно загружен на Яндекс.Диск.")
    finally:
        # Удаляем временный файл, чтобы на компьютере не оставалось лишних файлов
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            print("Временный файл удален.")


if __name__ == "__main__":
    main()