import os

import httpx

# KAVENEGAR_API_KEY = os.environ.get(
#     "KAVENEGAR_API_KEY",
#     "46576C335437325748487776565451666777465A534E2F32326E59696D7865724A58523974344C6B7A616B3D",
# )

KAVENEGAR_API_KEY = os.environ.get(
    "KAVENEGAR_API_KEY",
)

KAVENEGAR_SENDER = os.environ.get("KAVENEGAR_SENDER", "10005500550")
KAVENEGAR_API_URL = "https://api.kavenegar.com/v1"
SMS_TIMEOUT_SECONDS = 10.0


async def send_sms(phonenumber: str, otp: str) -> None:
    if not KAVENEGAR_API_KEY:
        print(otp)
        return

    url = f"{KAVENEGAR_API_URL}/{KAVENEGAR_API_KEY}/sms/send.json"
    params = {
        "sender": KAVENEGAR_SENDER,
        "receptor": phonenumber,
        "message": f"به Shahr Gpt خوش آمدید. کد تأیید شما: {otp}",
    }

    try:
        async with httpx.AsyncClient(timeout=SMS_TIMEOUT_SECONDS) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
        return True
    except httpx.HTTPError:
        # Avoid turning transient/provider SMS failures into a 500 response.
        print(otp)
        return False
