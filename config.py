import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
BOT_NICKNAME = os.getenv("BOT_NICKNAME")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

REFERRAL_BONUS = 500
FREE_VISIT_TARGET = 5

DB_FILE = r"D:\freelance\myrefbot\database.db"

