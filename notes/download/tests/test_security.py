__all__ = ["DownloadSecurityTests"]

import pathlib
import shutil
import tempfile

import django.test
import django.urls
import parameterized


class DownloadSecurityTests(django.test.TestCase):
    """Тесты безопасности скачивания файлов"""

    @classmethod
    def setUp(cls):
        cls.client = django.test.Client()
        cls.temp_dir = tempfile.mkdtemp()
        cls.test_dir = "test_security_files"

        test_dir_path = pathlib.Path(cls.temp_dir) / cls.test_dir
        test_dir_path.mkdir(parents=True, exist_ok=True)

        # Создаем тестовые файлы с различными расширениями
        test_files = {
            "malicious.exe": b"EXE content",
            "script.php": b"PHP content",
            "virus.js": b"JS content",
            "safe.pdf": b"PDF content",
        }

        for filename, content in test_files.items():
            file_path = test_dir_path / filename
            file_path.write_bytes(content)

    @parameterized.parameterized.expand(
        [
            "../secret.txt",
            "/etc/passwd",
            "../../../config.py",
            "",
        ],
    )
    @classmethod
    def tearDown(cls):
        temp_dir_path = pathlib.Path(cls.temp_dir)
        if temp_dir_path.exists():
            shutil.rmtree(cls.temp_dir)
