import streamlit as st
import google.generativeai as genai 
from googleapiclient.discovery import build
import requests
from bs4 import BeautifulSoup 
import random
# ✅ 新的寫法 (從雲端保險箱讀取)
import streamlit as st


# ================= 🔑 設定區 =================
# 試著從 Streamlit 的 secrets 讀取，如果讀不到(例如在本機跑)，就跳出提示
try:
    SEARCH_API_KEY = st.secrets["SEARCH_API_KEY"]
    CSE_ID = st.secrets["CSE_ID"]
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
except:
    st.error("找不到 API Key，請檢查 Secrets 設定！")
    st.stop()
# ============================================

# 設定頁面標題和圖示
st.set_page_config(page_title="旅遊禁忌搜查官", page_icon="🌍")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('models/gemini-2.0-flash')

def get_raw_content(url):
    try:
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.93 Safari/537.36'
        ]
        headers = {'User-Agent': random.choice(user_agents)}
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code != 200: return None
        soup = BeautifulSoup(response.text, 'html.parser')
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.extract()
        return " ".join(soup.get_text().split())[:8000]
    except:
        return None

def analyze_with_ai(location, text_data):
    prompt = f"""
    閱讀這篇關於「{location}」的文章，列出 3-5 點「當地旅遊禁忌」。
    格式：每點用圓點符號，不要標題，內容精簡。
    若無關回傳 "無"。
    文章：{text_data}
    """
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except:
        return "無"

def google_search(query):
    try:
        service = build("customsearch", "v1", developerKey=SEARCH_API_KEY)
        res = service.cse().list(q=query, cx=CSE_ID, num=5).execute()
        return res.get('items', [])
    except:
        return []

# === 網頁介面設計 ===
st.title("🌍 當地禁忌 AI 搜查官")
st.write("輸入你想去的地點，AI 會幫你掃描並整理出不能做的禁忌。")

# 輸入框
location = st.text_input("請輸入地點 (例如：日本、杜拜、埃及)", "")

# 按鈕與邏輯
if st.button("開始分析") and location:
    with st.spinner(f'正在全網搜索關於「{location}」的資料...'):
        results = google_search(f"{location} 旅遊 禁忌")
        
        found = False
        for item in results:
            content = get_raw_content(item.get('link'))
            if content:
                summary = analyze_with_ai(location, content)
                if summary and "無" not in summary and len(summary) > 10:
                    st.success("分析完成！")
                    st.markdown(f"### 🚫 【{location}】禁忌重點：")
                    st.markdown(summary)
                    st.caption(f"資料來源：{item.get('title')}")
                    found = True
                    break
        
        if not found:
            st.error("抱歉，找不到相關且可讀取的禁忌資訊。")