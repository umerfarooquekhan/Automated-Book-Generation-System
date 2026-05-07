import os
from dotenv import load_dotenv
from supabase import create_client, Client

# .env file load karein
load_dotenv()

# Environment variables get karein
url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")

# Supabase client initialize karein
supabase: Client = create_client(url, key)

def get_db():
    return supabase