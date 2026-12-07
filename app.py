import streamlit as st
import requests
import base64
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor
import time
from typing import List, Dict

SOURCES = [
    "https://raw.githubusercontent.com/morpheusadam/v2ray-config/main/subs/bundles/vless.txt",
    "https://raw.githubusercontent.com/morpheusadam/v2ray-config/main/subs/bundles/trojan.txt",
    "https://raw.githubusercontent.com/MatinGhanbari/v2ray-configs/main/subscriptions/filtered/subs/vless.txt",
    "https://raw.githubusercontent.com/MatinGhanbari/v2ray-configs/main/subscriptions/filtered/subs/trojan.txt",
    "https://raw.githubusercontent.com/barry-far/V2ray-config/main/Splitted-By-Protocol/vless.txt",
    "https://raw.githubusercontent.com/barry-far/V2ray-config/main/Splitted-By-Protocol/trojan.txt",
    "https://raw.githubusercontent.com/10Dream/sub-mod/main/sub/split/ws.txt",
    "https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/protocols/vless.txt",
    "https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/protocols/trojan.txt",
    "https://github.com/Au1rxx/free-vpn-subscriptions/raw/main/output/v2ray-base64.txt",
]

HEADERS = {"User-Agent": "Mozilla/5.0"}

st.set_page_config(page_title="Harvester", page_icon="🚀", layout="wide")

st.markdown("""
<style>
    .main {background-color: #0e1117;}
    .stApp {background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);}
    .server-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 16px;
        margin: 10px 0;
    }
    .protocol-vless {color: #bb86fc;}
    .protocol-trojan {color: #03dac6;}
    h1, h2, h3 {color: #ffffff !important;}
</style>
""", unsafe_allow_html=True)

st.title("🚀 VLESS & Trojan Harvester")
st.caption("Trouve les serveurs WebSocket. Utilise la barre de recherche pour filtrer (ex: 'zain', 'run.app', etc.)")

@st.cache_data(ttl=3600)
def fetch_all_configs() -> List[str]:
    all_lines = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = [executor.submit(requests.get, url, headers=HEADERS, timeout=12) for url in SOURCES]
        for fut in futures:
            try:
                r = fut.result()
                if r.status_code == 200:
                    text = r.text.strip()
                    try:
                        if not text.startswith(("vless://", "trojan://")) and len(text) > 100:
                            decoded = base64.b64decode(text).decode("utf-8", errors="ignore")
                            text = decoded
                    except Exception:
                        pass
                    all_lines.extend(text.splitlines())
            except Exception:
                continue
    configs = []
    seen = set()
    for line in all_lines:
        line = line.strip()
        if not line or line in seen:
            continue
        if line.startswith(("vless://", "trojan://")) and is_websocket(line):
            seen.add(line)
            configs.append(line)
    return configs

def is_websocket(uri: str) -> bool:
    low = uri.lower()
    return "type=ws" in low or "network=ws" in low or "type%3dws" in low or "websocket" in low

def parse_uri(uri: str) -> Dict:
    try:
        parsed = urlparse(uri)
        protocol = parsed.scheme
        host = parsed.hostname or ""
        port = parsed.port or 443
        query = parse_qs(parsed.query)
        name = parsed.fragment or "Sans nom"
        return {
            "uri": uri,
            "protocol": protocol.upper(),
            "host": host,
            "port": int(port),
            "name": name[:60],
        }
    except Exception:
        return {}

st.subheader("Paramètres")
max_servers = st.slider("Nombre max de serveurs à afficher", 10, 200, 100, step=10)
search_query = st.text_input("🔍 Rechercher un serveur (ex: zain, run.app, google, etc.)", "")

if st.button("🔄 Lancer la recherche", type="primary", use_container_width=True):
    with st.spinner("Récupération des configs depuis GitHub..."):
        raw_configs = fetch_all_configs()
    
    st.success(f"{len(raw_configs)} configs WebSocket trouvées. Filtrage en cours...")
    
    results_container = st.container()
    found_servers = []
    
    for i, uri in enumerate(raw_configs):
        p = parse_uri(uri)
        if p and p.get("host"):
            # Filtre par recherche si l'utilisateur a tapé quelque chose
            if search_query and search_query.lower() not in uri.lower():
                continue
                
            found_servers.append(p)
            if len(found_servers) >= max_servers:
                break

            # Affichage immédiat
            with results_container:
                st.markdown(f"""
                <div class="server-card">
                    <strong class="protocol-{p['protocol'].lower()}">{p['protocol']}</strong> 
                    • 🌍 <b>{p['host']}</b>
                    <br><small>Port: {p['port']} | {p['name']}</small>
                </div>
                """, unsafe_allow_html=True)
                st.code(p["uri"], language=None)
    
    st.success(f"✅ {len(found_servers)} serveurs affichés.")
    st.session_state["online"] = found_servers
