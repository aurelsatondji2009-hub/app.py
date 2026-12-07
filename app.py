import streamlit as st
import requests
import base64
import socket
import time
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor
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

st.set_page_config(page_title="Harvester Pro", page_icon="🚀", layout="wide")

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
    .ping-good {color: #00e676; font-weight: bold;}
    .ping-bad {color: #ff5252; font-weight: bold;}
    h1, h2, h3 {color: #ffffff !important;}
</style>
""", unsafe_allow_html=True)

st.title("🚀 VLESS & Trojan Harvester Pro")
st.caption("Trouve, teste le ping et trie les serveurs WebSocket les plus rapides.")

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
            "ping": 9999
        }
    except Exception:
        return {}

def get_ping(host: str, port: int) -> int:
    try:
        start = time.time()
        socket.create_connection((host, port), timeout=2.0)
        end = time.time()
        return int((end - start) * 1000)
    except:
        return 9999

st.subheader("Paramètres")
# Changement de la limite à 300
max_servers = st.slider("Nombre de serveurs à tester (max 300)", 10, 300, 100, step=10)
search_query = st.text_input("🔍 Rechercher (ex: zain, run.app, google, etc.)", "")

if st.button("🔄 Lancer la recherche, le test et le tri", type="primary", use_container_width=True):
    with st.spinner("Récupération des configs depuis GitHub..."):
        raw_configs = fetch_all_configs()
    
    st.success(f"{len(raw_configs)} configs WebSocket trouvées. Filtrage en cours...")
    
    filtered_servers = []
    for uri in raw_configs:
        p = parse_uri(uri)
        if p and p.get("host"):
            if search_query and search_query.lower() not in uri.lower():
                continue
            filtered_servers.append(p)
            if len(filtered_servers) >= max_servers:
                break

    if not filtered_servers:
        st.warning("Aucun serveur trouvé avec ces critères.")
    else:
        st.info(f"Test du ping sur {len(filtered_servers)} serveurs... (Cela peut prendre 1 à 2 minutes)")
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Test du ping
        for i, s in enumerate(filtered_servers):
            status_text.text(f"Test de {s['host']} ({i+1}/{len(filtered_servers)})...")
            s["ping"] = get_ping(s["host"], s["port"])
            progress_bar.progress((i + 1) / len(filtered_servers))
            
        progress_bar.empty()
        status_text.empty()
        
        # Tri par ping
        filtered_servers.sort(key=lambda x: x["ping"])
        
        st.success("✅ Test terminé ! Voici les serveurs triés du plus rapide au plus lent.")
        
        for s in filtered_servers:
            ping_color = "ping-good" if s["ping"] < 9999 else "ping-bad"
            ping_text = f"{s['ping']} ms" if s["ping"] < 9999 else "Hors ligne"
            
            st.markdown(f"""
            <div class="server-card">
                <strong class="protocol-{s['protocol'].lower()}">{s['protocol']}</strong> 
                • 🌍 <b>{s['host']}</b> 
                • <span class="{ping_color}">{ping_text}</span>
                <br><small>Port: {s['port']} | {s['name']}</small>
            </div>
            """, unsafe_allow_html=True)
            st.code(s["uri"], language=None)

st.markdown("---")
st.warning("⚠️ Attention : Les tests de ping depuis Streamlit peuvent être bloqués par leur réseau.")
