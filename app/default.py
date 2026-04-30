#!/usr/bin/python3
# -*- coding: utf-8 -*-
from mastodon import Mastodon
from mastodon.streaming import StreamListener
from oauth2client.service_account import ServiceAccountCredentials
import gspread
from util.fun import get_toot_status, get_data, sand_msg, is_mention, setting_option, has_keyword, extract_keyword, get_sheet_data
import random
import os
from dotenv import load_dotenv
import re
import time

load_dotenv()

# ======================================================
# 봇 설정 — 아래 값을 수정하세요
# ======================================================
BOTNAME = "봇이름"

# 키워드 시트 컬럼 번호 (키워드, 답변, 사용여부)
keywordNum = {"keyword": 1, "answer": 2, "use": 3}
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

setting_sheet = sh.worksheet("설정")
keyword_sheet = sh.worksheet("키워드")

# 마스토돈 계정 세팅
m = Mastodon(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    access_token=ACCESS_TOKEN,
    api_base_url=API_BASE_URL,
)

print(f'[LOGIN] {BOTNAME}')


def replace_random_patterns(answer):
    pattern = r"\{랜덤(.*?)\}"
    while "{랜덤" in answer:
        result = re.search(pattern, answer)
        answerReplace, answerCommand = result.group(0), result.group(1)
        answerKeyword, answerValue = answerCommand.split(':', 1)

        if answerKeyword == "시트":
            sheet = sh.worksheet(answerValue)
            randomNum = random.randint(1, len(sheet.get('A:A')))
            result = get_data(sheet, f"R{randomNum}C1")[0]

        elif answerKeyword == "답변":
            resultArr = answerValue.split('#')
            result = random.choice(resultArr)

        answer = answer.replace(answerReplace, str(result), 1)
    return answer


def replace_placeholders(answer, name):
    pattern = r"\{(\d+)D(\d+)\}"
    while re.search(pattern, answer):
        match = re.search(pattern, answer)
        matchAll, diceN, diceM = match.group(0), match.group(1), match.group(2)
        answer = answer.replace(matchAll, str(
            random.randint(int(diceN), int(diceM) * int(diceN))), 1)

    answer = answer.replace("{이름}", name)

    return answer


def replace_image(text):
    image_urls = []
    pattern = r'\{이미지:[^\}]+\}'
    matches = re.findall(pattern, text)

    for match in matches:
        url = match[5:-1]
        image_urls.append(url)

    modified_text = re.sub(pattern, ' ', text)

    return modified_text, image_urls


class Listener(StreamListener):

    def on_notification(self, notification):
        time.sleep(5)
        got, keyword, answer = '', '', ''
        useBot, useDM = setting_option(setting_sheet)

        try:
            if not useBot or not is_mention(notification):
                return

            toot_status, got, _ = get_toot_status(notification['status'])
            _, _, name, visibility = toot_status

            if not useDM and visibility == "direct":
                return

            if not has_keyword(got):
                return

            keyword = extract_keyword(got)
            print(f'[{BOTNAME}][MSG] {keyword}')

            keywordData = get_sheet_data(
                keyword_sheet, keywordNum, keyword)

            if keywordData is None or keywordData["use"] is False:
                return

            answer = keywordData["answer"]
            answer = replace_random_patterns(answer)
            answer = replace_placeholders(answer, name)
            answer, images = replace_image(answer)
            sand_msg(m, answer, toot_status, image_url=images)

        except Exception as e:
            print(f"[{BOTNAME}][Error] ", e)


def main():
    while True:
        try:
            m.stream_user(Listener())
        except Exception as e:
            print(f'[{BOTNAME}][Error occurred] {e}')
            time.sleep(120)


if __name__ == "__main__":
    main()
