#!/usr/bin/python3
# -*- coding: utf-8 -*-
from mastodon import Mastodon
from oauth2client.service_account import ServiceAccountCredentials
import gspread
import requests
from io import BytesIO
import os
import re
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

# ======================================================
# 봇 설정 — 아래 값을 수정하세요
# ======================================================
BOTNAME = "봇이름"
SHEET_NAME = "예약톳"
# ======================================================

GC_URL = os.getenv("GC_URL")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
API_BASE_URL = os.getenv("API_BASE_URL")

# 구글시트 세팅
scope = ["https://spreadsheets.google.com/feeds",
         "https://www.googleapis.com/auth/spreadsheets",
         "https://www.googleapis.com/auth/drive.file",
         "https://www.googleapis.com/auth/drive"]

creds = ServiceAccountCredentials.from_json_keyfile_name(
    "credentials.json", scope)
gc = gspread.authorize(creds)
sh = gc.open_by_url(GC_URL)

reservation_sheet = sh.worksheet(SHEET_NAME)

# 마스토돈 계정 세팅
m = Mastodon(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    access_token=ACCESS_TOKEN,
    api_base_url=API_BASE_URL,
)


def kst_to_utc(kst_hour):
    utc_hour = (int(kst_hour) - 9) % 24
    return utc_hour


def upload_image_from_url(image_url):
    try:
        response = requests.get(image_url)
        response.raise_for_status()
        image_data = BytesIO(response.content)
        media = m.media_post(
            image_data, mime_type=response.headers.get('Content-Type'))
        return media['id']
    except Exception as e:
        print(f"[{BOTNAME}][예약톳][이미지 오류] {e}")
        return None


def replace_image(text):
    image_urls = []
    pattern = r'\{이미지:[^\}]+\}'
    matches = re.findall(pattern, text)

    for match in matches:
        url = match[5:-1]
        image_urls.append(url)

    modified_text = re.sub(pattern, ' ', text)
    return modified_text, image_urls


def post_status(msg, visibility='public', image_urls=None):
    try:
        if msg:
            msg = msg.replace('\\n', '\n')

        media_ids = []
        if image_urls:
            for url in image_urls:
                media_id = upload_image_from_url(url)
                if media_id:
                    media_ids.append(media_id)

        m.status_post(
            msg,
            visibility=visibility,
            media_ids=media_ids if len(media_ids) > 0 else None
        )
        print_msg = msg.replace('\n', '')
        print(f"[{BOTNAME}][예약톳] {print_msg}")
    except Exception as e:
        print(f"[{BOTNAME}][예약톳][Error] {e}")


def main():
    reservation_list = reservation_sheet.get_all_values()[2:]

    now_utc = datetime.utcnow()
    now_kst = now_utc + timedelta(hours=9)
    now_kst_day = f"{now_kst.month:02d}.{now_kst.day:02d}"
    now_hour = datetime.today().hour

    print(f"[{BOTNAME}][예약톳] start hour(server): {now_hour}, KST day: {now_kst_day}")

    for reservation in reservation_list:
        day = reservation[0] if len(reservation) > 0 else ""
        hour = reservation[1] if len(reservation) > 1 else ""
        msg = reservation[2] if len(reservation) > 2 else ""
        visibility = reservation[3] if len(reservation) > 3 else "public"
        use = reservation[4] if len(reservation) > 4 else "FALSE"

        if hour == "":
            continue

        if use == 'FALSE':
            continue

        # 날짜가 지정된 경우에만 비교 (빈값이면 매일 실행)
        if day.strip() and day.strip() != now_kst_day:
            continue

        if kst_to_utc(hour) != now_hour:
            continue

        if not visibility:
            visibility = 'public'

        if msg:
            msg, images = replace_image(msg)
            post_status(msg, visibility=visibility, image_urls=images)


if __name__ == "__main__":
    main()
