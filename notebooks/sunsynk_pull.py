import asyncio
import datetime
import os
import requests
import rsa
import base64
import hashlib
import dotenv
from pass_encryption.encrypt import encrypt_password
dotenv.load_dotenv()

from sunsynk.client import SunsynkClient
nonce = "1763383479611"  # can generate dynamically
api_url = "https://api.sunsynk.net"
public_key_url = f"{api_url}/anonymous/publicKey?nonce={nonce}&source=sunsynk&sign=some_sign"
plants_endpoint = f"{api_url}/api/v1/plants?page=1&limit=10&name=&status="
r = requests.get(public_key_url)
key_data = r.json()["data"]
key_bytes = base64.b64decode(key_data)

# Load into rsa.PublicKey
pubkey = rsa.PublicKey.load_pkcs1_openssl_der(key_bytes)

# Now you can encrypt the password
password = os.getenv('SUNSYNK_PASSWORD')
encrypted_password = rsa.encrypt(password.encode("utf-8"), pubkey)
encrypted_password_hex = encrypted_password.hex()
print(encrypted_password_hex)
sunsynk_username = os.getenv('SUNSYNK_USERNAME')
sunsynk_password = encrypted_password

sign_str = nonce + sunsynk_username + "sunsynk" + "csp-web"
sign = hashlib.sha256(sign_str.encode("utf-8")).hexdigest()
payload = {
    "username": sunsynk_username,
    "password": encrypt_password(password),
    "client_id": "csp-web",
    "source": "sunsynk",
    "grant_type": "password"
}
async def main():
   
    login = requests.post('https://api.sunsynk.net/oauth/token/new', json=payload, verify=False)

    access_token = login.json().get('data').get("access_token")
    PLANTS_URL = "{root}/api/v1/plants?page={page}&limit=10&name=&status="
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
        "Connection": "keep-alive"
    }   

    response = requests.get(PLANTS_URL.format(root=api_url, page="1"), headers=headers)
    plants = response.json().get("data")
    infos = plants.get("infos")
    pages = plants.get("total")
    for page in range(2, pages + 1) if pages > 1 else []:
        paged_url = PLANTS_URL.format(page) 
        response = requests.get(paged_url, headers=headers)
        more_plants = response.json().get("data").get("infos")
        infos.extend(more_plants)
    for plant in infos:
        plant_id = plant.get("id")
        plant_name = plant.get("name")
        print(f"Plant ID: {plant_id}, Plant Name: {plant_name}")
        today = datetime.date.today()
        date_str = today.strftime("%Y-%m-%d")
        plant_details_url = f"{api_url}/api/v1/plant/energy/{plant_id}/day?lan=en&date={date_str}&id={plant_id}"
        plant_details = requests.get(plant_details_url, headers=headers)
        print(plant_details.json())
asyncio.run(main())