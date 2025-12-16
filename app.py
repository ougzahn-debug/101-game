import streamlit as st
import random
import base64
import time

# --- SAYFA AYARLARI ---
st.set_page_config(page_title="101 - WhatsApp Edition", page_icon="💣", layout="centered")

# --- WHATSAPP TEMA (CSS) ---
st.markdown("""
    <style>
    /* Ana Arka Plan */
    .stApp {
        background-color: #ECE5DD;
    }
    
    /* Başlık */
    h1 {
        color: #075E54;
        font-family: 'Helvetica', sans-serif;
        text-align: center;
    }
    
    /* Butonlar (Genel) */
    div.stButton > button {
        background-color: #FFFFFF;
        color: #4a4a4a;
        border-radius: 10px;
        border: none;
        border-bottom: 2px solid #d1d1d1;
        font-weight: bold;
        width: 100%;
        height: 50px;
    }
    div.stButton > button:hover {
        background-color: #f0f0f0;
        color: #075E54;
        border-color: #075E54;
    }
    
    /* Oyuncu Kartları (Metin Kutuları) */
    .player-card {
        background-color: white;
        padding: 10px;
        border-radius: 10px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        text-align: center;
        margin-bottom: 10px;
        font-weight: bold;
        color: #121212;
    }
    .active-turn {
        border: 2px solid #128C7E;
        background-color: #DCF8C6;
    }
    .eliminated {
        background-color: #ffcccc;
        border: 2px solid #FF3B30;
        color: #FF3B30;
        text-decoration: line-through;
    }
    
    /* Bilgi Mesajları */
    .stAlert {
        background-color: white;
        color: #075E54;
    }
    </style>
""", unsafe_allow_html=True)

# --- SES EFEKTİ FONKSİYONU ---
def autoplay_audio(file_path: str):
    with open(file_path, "rb") as f:
        data = f.read()
        b64 = base64.b64encode(data).decode()
        md = f"""
            <audio autoplay="true">
            <source src="data:audio/wav;base64,{b64}" type="audio/wav">
            </audio>
            """
        st.markdown(md, unsafe_allow_html=True)

# --- EĞLENCELİ MESAJLAR ---
FUNNY_MESSAGES = [
    "Gruptan ayrıldı...", "Mavi tık yedi!", "Engellendi!", 
    "Bağlantı koptu!", "Medya yüklenemedi.", "Admin tarafından atıldı.", 
    "Çevrimdışı oldu.", "Hesabı sildi."
]

# --- SESSION STATE (DURUM YÖNETİMİ) ---
if 'game_active' not in st.session_state:
    st.session_state.game_active = False
if 'players' not in st.session_state:
    st.session_state.players = []
if 'clicked_buttons' not in st.session_state:
    st.session_state.clicked_buttons = set()
if 'current_turn' not in st.session_state:
    st.session_state.current_turn = 0
if 'boom_triggered' not in st.session_state:
    st.session_state.boom_triggered = False
if 'game_over' not in st.session_state:
    st.session_state.game_over = False
if 'loser_name' not in st.session_state:
    st.session_state.loser_name = ""

# --- OYUN MANTIĞI ---

def start_game(player_list, max_num):
    # Veri doğrulama
    validated_players = []
    chosen_numbers = set()
    
    for p in player_list:
        name = p['name'].strip()
        try:
            num = int(p['number'])
        except:
            st.error(f"{name or 'Bir oyuncu'} geçersiz sayı girdi!")
            return

        if not (1 <= num <= max_num):
            st.error(f"{name}: Sayı 1 ile {max_num} arasında olmalı.")
            return
        if num in chosen_numbers:
            st.error(f"{num} sayısı birden fazla kişi tarafından seçilmiş!")
            return
        
        chosen_numbers.add(num)
        validated_players.append({'name': name, 'number': num, 'status': 'active'})
    
    if len(validated_players) < 2:
        st.error("En az 2 oyuncu gerekli.")
        return

    st.session_state.players = validated_players
    st.session_state.max_number = max_num
    st.session_state.game_active = True
    st.session_state.clicked_buttons = set()
    st.session_state.current_turn = 0
    st.session_state.game_over = False
    st.session_state.boom_triggered = False
    st.rerun()

def handle_click(number):
    st.session_state.clicked_buttons.add(number)
    
    # Patlama Kontrolü
    hit_player = None
    active_players_indices = [i for i, p in enumerate(st.session_state.players) if p['status'] == 'active']
    
    for i in active_players_indices:
        if st.session_state.players[i]['number'] == number:
            hit_player = i
            break
    
    if hit_player is not None:
        # BOOM!
        st.session_state.players[hit_player]['status'] = 'eliminated'
        st.session_state.boom_triggered = True
        
        # Oyun Bitti mi?
        remaining = [p for p in st.session_state.players if p['status'] == 'active']
        if len(remaining) == 1:
            st.session_state.game_over = True
            st.session_state.loser_name = remaining[0]['name']
            st.session_state.boom_triggered = True # Son seste çalsın
        
        # Sırayı sıfırla veya güncelle (elenen kişi sıradan çıkar)
        # Basitlik için sırayı bir sonrakine kaydırıyoruz, elenenleri atlayarak
    
    # Sırayı Değiştir
    active_indices = [i for i, p in enumerate(st.session_state.players) if p['status'] == 'active']
    if active_indices:
        current_idx = st.session_state.current_turn
        # Bir sonraki aktif oyuncuyu bul
        next_turn = (current_idx + 1) % len(st.session_state.players)
        while st.session_state.players[next_turn]['status'] != 'active':
            next_turn = (next_turn + 1) % len(st.session_state.players)
        st.session_state.current_turn = next_turn

# --- ARAYÜZ (UI) ---

# Ses Efekti Çalma (State'e göre)
if st.session_state.boom_triggered:
    # "patlama.wav" dosyası app.py ile aynı klasörde olmalı
    try:
        autoplay_audio("patlama.wav")
    except:
        pass # Dosya yoksa hata verme
    st.session_state.boom_triggered = False # Sesi bir kere çal

# 1. KURULUM EKRANI
if not st.session_state.game_active:
    st.title("💣 101 - WhatsApp Mod")
    
    col1, col2 = st.columns(2)
    num_players = col1.number_input("Oyuncu Sayısı", min_value=2, max_value=12, value=4)
    max_num = col2.number_input("Oyun Kaçta Bitsin?", min_value=10, max_value=200, value=101)
    
    st.write("---")
    
    temp_players = []
    for i in range(num_players):
        c1, c2 = st.columns([2, 1])
        name = c1.text_input(f"{i+1}. Oyuncu İsmi", value=f"Oyuncu {i+1}", key=f"name_{i}")
        # type="password" sayesinde sayı gizli kalır (Hayalet Giriş)
        number = c2.text_input(f"Gizli Sayı (1-{max_num})", type="password", key=f"num_{i}")
        temp_players.append({'name': name, 'number': number})
    
    if st.button("OYUNU BAŞLAT", use_container_width=True):
        start_game(temp_players, max_num)

# 2. OYUN EKRANI
else:
    # Oyun Sonu Ekranı
    if st.session_state.game_over:
        st.balloons()
        st.markdown(f"""
            <div style="background-color: #075E54; color: white; padding: 20px; border-radius: 15px; text-align: center;">
                <h1>OYUN BİTTİ!</h1>
                <h2>Kaybeden: {st.session_state.loser_name}</h2>
                <p>Hesaplar ona ait!</p>
            </div>
        """, unsafe_allow_html=True)
        
        if st.button("YENİ GRUP KUR (Başa Dön)", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
            
    else:
        # Oyuncu Durum Paneli (Üst Kısım)
        st.markdown("### 🟢 Çevrimiçi Oyuncular")
        
        # Grid mantığıyla oyuncuları göster
        cols = st.columns(4)
        for i, p in enumerate(st.session_state.players):
            style_class = "player-card"
            status_text = "Çevrimiçi"
            
            if p['status'] == 'eliminated':
                style_class += " eliminated"
                status_text = "AYRILDI"
            elif i == st.session_state.current_turn:
                style_class += " active-turn"
                status_text = "Yazıyor..."
            
            with cols[i % 4]:
                st.markdown(f"""
                    <div class="{style_class}">
                        <div>{p['name']}</div>
                        <div style="font-size: 0.8em; color: #555;">{status_text}</div>
                    </div>
                """, unsafe_allow_html=True)

        st.write("---")
        
        # SAYI TABLOSU (GRID)
        # Mobilde rahat basılsın diye 5 sütunlu yapıyoruz
        grid_cols = 5 
        columns = st.columns(grid_cols)
        
        for i in range(1, st.session_state.max_number + 1):
            col_idx = (i - 1) % grid_cols
            
            # Buton Mantığı
            if i in st.session_state.clicked_buttons:
                # Eğer tıklanmışsa, bu sayının kime ait olduğunu bul (Patlama mı Güvenli mi?)
                is_bomb = False
                for p in st.session_state.players:
                    if p['number'] == i:
                        is_bomb = True
                        break
                
                if is_bomb:
                    columns[col_idx].error("🚫") # Patlamış buton
                else:
                    columns[col_idx].write("") # Görünmez (Boşluk)
            else:
                # Tıklanmamış buton
                if columns[col_idx].button(f"{i}", key=f"btn_{i}"):
                    handle_click(i)
                    st.rerun()