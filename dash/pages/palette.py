import os
import logging
import plotly.express as px
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
import hashlib

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

base_dir = Path(__file__).resolve().parents[1]
outside_path = base_dir/"parquet"/"clustered_data.parquet"
env_path = base_dir/".env"

# GET MAPBOX TOKEN
load_dotenv(dotenv_path=env_path)
mapbox_token = os.getenv("MAPBOX_TOKEN")

# LOAD DATAFRAME
df = pd.read_parquet(outside_path)
log.info(f"Reading from {outside_path}")

# GLOBAL COLOR PALETTE
palette = (
        px.colors.qualitative.G10
        + px.colors.qualitative.Plotly
        + px.colors.qualitative.Dark24
        + px.colors.qualitative.D3
        + px.colors.qualitative.Light24
)
len_colors = len(palette)


def hash_genus(label: str) -> str:
    digest = hashlib.md5(label.encode()).hexdigest()
    return palette[int(digest, 16) % len_colors]


all_genus = df["genus"].dropna().unique().astype(str)
color_map_global = {g: hash_genus(g) for g in all_genus}
color_map_global["Misc"] = "lightgray"
