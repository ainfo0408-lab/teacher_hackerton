# Vercel Python(서버리스) 진입점.
# 저장소 루트의 app.py를 임포트할 수 있도록 경로를 추가한 뒤 Flask WSGI 앱을 노출한다.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app  # noqa: E402  (Vercel이 이 'app' WSGI 콜러블을 사용)
