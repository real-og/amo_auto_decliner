import re
import time
import requests

import config_io

AMO_URL = config_io.get_value('AMO_URL')
PIPELINE_ID = config_io.get_value('PIPELINE_ID')
AMO_TOKEN = config_io.get_value('AMO_TOKEN')

POLLING_TIMEOUT = 15



HEADERS = {
    "Authorization": f"Bearer {AMO_TOKEN}",
    "Content-Type": "application/json",
}


def norm_phone(phone):
    digits = re.sub(r"\D", "", str(phone))

    if digits.startswith("80") and len(digits) == 11:
        digits = "375" + digits[2:]

    if digits.startswith("0") and len(digits) == 10:
        digits = "375" + digits[1:]

    if len(digits) == 9:
        digits = "375" + digits

    return digits


def load_phones():
    phones = set()

    with open("phones.txt", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()

            if not line:
                continue

            phone = line.split()[0]  
            phones.add(norm_phone(phone))

    return phones


def get_phone_from_unsorted(item):
    phone = item.get("metadata", {}).get("from")
    return norm_phone(phone) if phone else None


def get_unsorted():
    r = requests.get(
        f"{AMO_URL}/api/v4/leads/unsorted",
        headers=HEADERS,
        params={
            "limit": 250,
            "filter[pipeline_id]": PIPELINE_ID,
            "filter[category][]": "sip",
        },
    )
    r.raise_for_status()
    return r.json().get("_embedded", {}).get("unsorted", [])


def delete_unsorted(uid):
    r = requests.delete(
        f"{AMO_URL}/api/v4/leads/unsorted/{uid}/decline",
        headers=HEADERS,
    )
    print("deleted", uid, r.status_code)


def main():
    while True:
        blacklist = load_phones()
        unsorted = get_unsorted()

        for item in unsorted:
            uid = item.get("uid")
            phone = str(get_phone_from_unsorted(item))

            if phone and phone in blacklist:
                print("match", uid, phone)
                delete_unsorted(uid)

        time.sleep(POLLING_TIMEOUT)


if __name__ == "__main__":
    main()