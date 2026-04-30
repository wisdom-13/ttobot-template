# -*- coding:utf8 -*-
import re

JOSA_PAIRD = {
    u"(이)가": (u"이", u"가"),
    u"(와)과": (u"과", u"와"),
    u"(을)를": (u"을", u"를"),
    u"(은)는": (u"은", u"는"),
    u"(으)로": (u"으로", u"로"),
    u"(아)야": (u"아", u"야"),
    u"(이)여": (u"이여", u"여"),
    u"(이)라": (u"이라", u"라"),
}

JOSA_REGEX = re.compile(
    r"\(이\)가|\(와\)과|\(을\)를|\(은\)는|\(아\)야|\(이\)여|\(으\)로|\(이\)라")


def choose_josa(prev_char, josa_key, josa_pair):
    char_code = ord(prev_char)

    if char_code < 0xac00 or char_code > 0xD7A3:
        return josa_pair[1]

    local_code = char_code - 0xac00
    jong_code = local_code % 28

    if jong_code == 0:
        return josa_pair[1]

    if josa_key == u"(으)로":
        if jong_code == 8:
            return josa_pair[1]

    return josa_pair[0]


def replace_josa(src):
    tokens = []
    base_index = 0
    for mo in JOSA_REGEX.finditer(src):
        prev_token = src[base_index:mo.start()]
        prev_char = prev_token[-1]
        tokens.append(prev_token)

        josa_key = mo.group()
        tokens.append(choose_josa(prev_char, josa_key, JOSA_PAIRD[josa_key]))

        base_index = mo.end()

    tokens.append(src[base_index:])
    return ''.join(tokens)
