"""
SMS Bot for Render.com
7/24 FREE Hosting
"""
import os
import time
import requests
from flask import Flask
import threading
from datetime import datetime

# ================= CONFIG =================
API_KEY = os.environ.get('API_KEY', '25d9d9d1e32831418f5bf042fb668817')
TELEGRAM_TOKEN = os.environ.get('TELEGRAM_TOKEN', '7901886805:AAFJHl6-eM0t9tNIvtli4Mda6T7ze5bLM68')
CHAT_ID = os.environ.get('CHAT_ID', '8229373337')
SERVICE_ID = os.environ.get('SERVICE_ID', 'wa')  # WhatsApp
COUNTRY_ID = os.environ.get('COUNTRY_ID', '7')   # Azerbaijan
DESIRED_PREFIXES = ["050", "055", "070"]
API_URL = "https://api.grizzlysms.com/stubs/handler_api.php"
# ==========================================

app = Flask(__name__)

def log_msg(msg):
    """Log kaydı"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {msg}")
    return msg

def telegram_send(text):
    """Telegram'a mesaj gönder"""
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        data = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
        requests.post(url, json=data, timeout=5)
        return True
    except:
        return False

def grizzly_api(action, **kwargs):
    """Grizzly API çağrısı"""
    params = {"api_key": API_KEY, "action": action}
    params.update(kwargs)
    
    try:
        response = requests.get(API_URL, params=params, timeout=30)
        return response.text.strip()
    except Exception as e:
        return f"ERROR:{e}"

@app.route('/')
def home():
    """Ana sayfa"""
    return f"""
    <html>
    <body style="font-family: Arial; padding: 20px;">
        <h1>🤖 SMS Bot Aktif</h1>
        <p>Son kontrol: {datetime.now().strftime('%H:%M:%S')}</p>
        <p><a href="/health">Health Check</a></p>
        <p><a href="/ping">Ping (for UptimeRobot)</a></p>
    </body>
    </html>
    """

@app.route('/health')
def health():
    return 'OK'

@app.route('/ping')
def ping():
    return 'pong'

def bot_main():
    """Ana bot döngüsü"""
    log_msg("Bot başlatılıyor...")
    telegram_send("🚀 <b>SMS Bot Render.com'da başladı!</b>")
    
    while True:
        try:
            # 1. Numara al
            response = grizzly_api("getNumber", service=SERVICE_ID, country=COUNTRY_ID)
            log_msg(f"API: {response[:50]}")
            
            if response.startswith("ACCESS_NUMBER:"):
                # Format: ACCESS_NUMBER:id:numara
                parts = response.split(":")
                if len(parts) >= 3:
                    activation_id = parts[1]
                    phone_number = parts[2]
                    
                    log_msg(f"📞 Numara: {phone_number}")
                    telegram_send(f"📞 <b>Yeni Numara:</b>\n{phone_number}")
                    
                    # 2. Kriter kontrol
                    prefix_match = any(phone_number.startswith(p) for p in DESIRED_PREFIXES)
                    contains_211 = '211' in phone_number
                    
                    if prefix_match and contains_211:
                        # 🎯 HEDEF BULUNDU
                        telegram_send(f"""
🎯 <b>HEDEF NUMARA BULUNDU!</b>

📱 <b>Numara:</b> {phone_number}
🔢 <b>ID:</b> {activation_id}
✅ <b>Uygun Prefix:</b> {[p for p in DESIRED_PREFIXES if phone_number.startswith(p)][0]}
🔍 <b>Pattern:</b> '211' içeriyor

⏳ <i>Kod bekleniyor...</i>
                        """)
                        
                        # 3. Kodu bekle (10 deneme)
                        for attempt in range(1, 11):
                            log_msg(f"Kod bekleniyor... Deneme {attempt}/10")
                            time.sleep(20)  # 20 saniye bekle
                            
                            code_response = grizzly_api("getStatus", id=activation_id)
                            
                            if code_response.startswith("STATUS_OK:"):
                                # KOD ALINDI
                                code = code_response.split(":")[1]
                                telegram_send(f"""
✅ <b>KOD ALINDI!</b>

📱 <b>Numara:</b> {phone_number}
🔢 <b>Kod:</b> <code>{code}</code>

✔️ <i>Numara onaylanıyor...</i>
                                """)
                                
                                # Numarayı onayla
                                grizzly_api("setStatus", status="8", id=activation_id)
                                log_msg(f"✅ Kod: {code} - Onaylandı")
                                break
                                
                            elif code_response == "STATUS_WAIT_CODE":
                                continue  # Beklemeye devam
                            else:
                                log_msg(f"Kod yanıtı: {code_response}")
                                break
                    
                    else:
                        # ❌ Kriterlere uymuyor - İPTAL
                        log_msg(f"❌ Uymadı: {phone_number}")
                        grizzly_api("setStatus", status="-1", id=activation_id)
                        telegram_send(f"❌ <b>İptal Edildi:</b>\n{phone_number}")
                
                else:
                    log_msg(f"⚠️ Geçersiz format: {response}")
            
            elif "NO_NUMBERS" in response:
                log_msg("⏳ Mevcut numara yok, 30s bekleniyor...")
                time.sleep(30)
                continue
                
            elif "NO_BALANCE" in response:
                log_msg("💸 BAKİYE YOK!")
                telegram_send("⚠️ <b>GRIZZLY SMS BAKİYESİ YETERSİZ!</b>")
                time.sleep(300)  # 5 dakika bekle
                continue
                
            else:
                log_msg(f"⚠️ API hatası: {response}")
                time.sleep(30)
            
            # Normal bekleme
            time.sleep(10)
            
        except KeyboardInterrupt:
            log_msg("⏹ Bot durduruldu")
            telegram_send("⏹ <b>Bot durduruldu</b>")
            break
            
        except Exception as e:
            log_msg(f"🔥 KRİTİK HATA: {e}")
            telegram_send(f"🔥 <b>Bot Hatası:</b>\n{str(e)[:200]}")
            time.sleep(60)

# ================= BAŞLAT =================
if __name__ == "__main__":
    # Bot'u thread'de başlat
    bot_thread = threading.Thread(target=bot_main, daemon=True)
    bot_thread.start()
    
    # Flask'ı başlat (Render PORT kullanır)
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
