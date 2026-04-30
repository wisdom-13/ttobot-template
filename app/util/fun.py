import requests
import re
from io import BytesIO
from util import pyjosa


def cleanhtml(raw_html):
    CLEANR = re.compile('<.*?>')
    cleantext = re.sub(CLEANR, '', raw_html)
    return cleantext


def get_data(sheet, field):
    try:
        return sheet.get(field, value_render_option="UNFORMATTED_VALUE")[0]
    except Exception as e:
        print(f"[getData] ({sheet})", e)
        return "Error"


def get_sheet_data(sheet, sheet_num, value, in_column=1):
    find = sheet.find(value, in_column=in_column, case_sensitive=True)
    if find is None:
        return None

    look = find.row
    result = get_data(sheet, f"R{look}C1:R{look}C{len(sheet_num)}")

    if result == "Error":
        return None

    data = {"look": look}

    row_len = len(result)
    for name, index in sheet_num.items():
        pos = index - 1
        if pos < row_len:
            data[name] = result[pos]
        else:
            data[name] = ''

    return data


def upload_image_from_url(m, image_url):
    try:
        response = requests.get(image_url)
        response.raise_for_status()
        image_data = BytesIO(response.content)

        media = m.media_post(
            image_data, mime_type=response.headers['Content-Type'])
        return media['id']
    except requests.exceptions.RequestException as e:
        print("Error downloading image:", e)
        return None
    except Exception as e:
        print("Error uploading image:", e)
        return None


def sand_msg(m, msg, toot_status, image_url=''):
    id, acct, _, visibility = toot_status

    MAX_LENGTH = 480
    in_reply_to_id = id
    msg = msg.replace('\\n', '\n')
    acct = f'@{acct}'

    media_ids = []
    if image_url:
        if isinstance(image_url, str):
            image_url = [image_url]

        for url in image_url:
            media_id = upload_image_from_url(m, url)
            if media_id:
                media_ids.append(media_id)

    if msg:
        msg_parts = msg.split('(===)')
        attach_to_last = len(msg_parts) > 1 and len(media_ids) > 0

        reply_id = in_reply_to_id
        for part_idx, part in enumerate(msg_parts):
            sub_parts = [part[i:i + MAX_LENGTH]
                         for i in range(0, len(part), MAX_LENGTH)]

            for sub_idx, sub_part in enumerate(sub_parts):
                is_first_toot = (part_idx == 0 and sub_idx == 0)
                is_last_toot = (part_idx == len(msg_parts) -
                                1 and sub_idx == len(sub_parts) - 1)
                should_attach_media = False
                if len(media_ids) > 0:
                    if attach_to_last:
                        should_attach_media = is_last_toot
                    else:
                        should_attach_media = is_first_toot

                toot = m.status_post(
                    f"{acct}\n{pyjosa.replace_josa(sub_part)}",
                    in_reply_to_id=reply_id,
                    visibility=visibility,
                    media_ids=media_ids if should_attach_media else None
                )
                reply_id = toot['id']

        print_msg = msg.replace('\n', '')
        print(f'[REPLY] {acct} / {print_msg}')
        return reply_id
    else:
        return None


def is_mention(notification):
    return notification['type'] == 'mention'


def setting_option(setting_sheet):
    useBot, useDM = get_data(setting_sheet, "R2C1:R2C2")
    return useBot, useDM


def has_keyword(got):
    return '[' in got and ']' in got and got.find('[') + 1 < got.find(']')


def extract_keyword(got):
    return got[got.find('[') + 1:got.find(']')]


def get_toot_status(status):
    id = status['id']
    acct = status['account']['acct']
    name = status['account']['display_name']
    visibility = status['visibility']
    got = cleanhtml(status['content'])
    in_reply_to_id = status['in_reply_to_id']
    return [id, acct, name, visibility], got, in_reply_to_id
