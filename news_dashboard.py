import feedparser
import os
import time
import requests
import ssl
import urllib3
import threading
from datetime import datetime
from flask import Flask  # 必須在 requirements.txt 加入 flask

# ────────────────────────────────────────────────────────────────
# 1. 環境修復與 Flask 配置
# ────────────────────────────────────────────────────────────────

app = Flask(__name__)
# 儲存全域新聞資料，讓 Flask 可以讀取
latest_news_data = {}

# 隱藏 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    if hasattr(ssl, '_create_unverified_context'):
        ssl._create_default_https_context = ssl._create_unverified_context
except Exception:
    pass

RSS_CONFIG = {
    "📰 即時新聞": [
        "https://news.ltn.com.tw/rss/all.xml",
        "https://www.cna.com.tw/rss/aall.aspx",
        "https://tw.news.yahoo.com/rss/realtime"
    ],
    "💰 財經": [
        "https://news.ltn.com.tw/rss/business.xml",
        "https://udn.com/rssfeed/news/2/FIN",
        "https://tw.news.yahoo.com/rss/finance"
    ],
    "🤖 科技": [
        "https://www.ithome.com.tw/rss",
        "https://technews.tw/rss/",
        "https://www.bnext.com.tw/rss"
    ],
    "🏠 生活": [
        "https://news.ltn.com.tw/rss/life.xml",
        "https://www.cna.com.tw/rss/alife.aspx",
        "https://tw.news.yahoo.com/rss/lifestyle"
    ]
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
}

# ────────────────────────────────────────────────────────────────
# 2. 核心抓取邏輯 (維持原邏輯，改為更新全域變數)
# ────────────────────────────────────────────────────────────────

def fetch_news_data():
    global latest_news_data
    while True:
        try:
            final_data = {}
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 正在同步新聞來源...")
            
            for category, urls in RSS_CONFIG.items():
                articles = []
                for url in urls:
                    try:
                        response = requests.get(url, headers=HEADERS, timeout=8, verify=False)
                        if response.status_code == 200:
                            feed = feedparser.parse(response.content)
                            if feed.entries:
                                for entry in feed.entries:
                                    title = entry.get('title')
                                    if not title or str(title).strip().lower() in ['none', 'null', '']:
                                        continue
                                    
                                    pub_date = "最近"
                                    published_parsed = entry.get('published_parsed')
                                    if published_parsed:
                                        dt = datetime(*published_parsed[:6])
                                        if dt.year > 2000:
                                            pub_date = dt.strftime("%m-%d %H:%M")

                                    articles.append({
                                        'title': str(title).strip(),
                                        'link': entry.get('link', '#'),
                                        'source': category,
                                        'date': pub_date
                                    })
                                
                                if articles:
                                    print(f"✅ {category}: 成功抓取")
                                    break 
                    except:
                        continue
                
                final_data[category] = articles[:12]
            
            latest_news_data = final_data
            print("✨ 全域新聞資料已更新")
            time.sleep(600) # 每 10 分鐘抓一次
        except Exception as e:
            print(f"⚠️ 抓取異常: {e}")
            time.sleep(60)

# ────────────────────────────────────────────────────────────────
# 3. Flask 路由 (直接回傳 HTML)
# ────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    data_dict = latest_news_data
    
    if not data_dict:
        return "<h1>新聞讀取中，請稍後並重新整理頁面...</h1>", 202

    html_template = f"""
    <!DOCTYPE html>
    <html lang="zh-TW">
    <head>
        <meta charset="UTF-8">
        <meta http-equiv="refresh" content="600">
        <title>新聞動態儀表板</title>
        <link href="https://cdnjs.cloudflare.com/ajax/libs/bootstrap/5.3.0/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background-color: #f0f2f5; font-family: "Microsoft JhengHei", sans-serif; padding-top: 80px; }}
            .header-bar {{ background: #ffffff; padding: 12px 0; box-shadow: 0 2px 10px rgba(0,0,0,0.1); position: fixed; top: 0; width: 100%; z-index: 1000; }}
            .filter-panel {{ background: white; border-radius: 12px; padding: 15px; margin-bottom: 25px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }}
            .category-section {{ margin-bottom: 40px; }}
            .category-title {{ border-left: 6px solid #0d6efd; padding-left: 15px; margin-bottom: 20px; font-weight: bold; color: #333; }}
            .news-card {{ border: none; border-radius: 12px; transition: all 0.2s; height: 100%; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
            .news-card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 15px rgba(0,0,0,0.1); }}
            .news-link {{ font-size: 1.05rem; font-weight: 600; color: #2c3e50; text-decoration: none; line-height: 1.4; display: block; }}
            .badge-source {{ background: #e9f2ff; color: #0d6efd; font-weight: 600; border-radius: 6px; }}
        </style>
    </head>
    <body>
        <div class="header-bar">
            <div class="container d-flex justify-content-between align-items-center">
                <h3 class="m-0 fw-bold text-primary">📰 新聞動態監控</h3>
                <div class="text-end">
                    <span class="text-muted small me-3">更新時間：{now}</span>
                    <button onclick="location.reload()" class="btn btn-primary btn-sm rounded-pill px-3">🔄 手動更新</button>
                </div>
            </div>
        </div>
        <div class="container">
            <div class="filter-panel">
                <div class="d-flex align-items-center flex-wrap">
                    <span class="me-3 fw-bold">主題篩選：</span>
                    <div class="form-check form-check-inline">
                        <input class="form-check-input" type="checkbox" id="selectAll" checked onclick="toggleAll(this)">
                        <label class="form-check-label fw-bold" for="selectAll">顯示全部</label>
                    </div>
    """
    for i, cat in enumerate(data_dict.keys()):
        html_template += f"""
                    <div class="form-check form-check-inline">
                        <input class="form-check-input cat-cb" type="checkbox" id="cb-{i}" data-target="sec-{i}" checked onclick="syncUI()">
                        <label class="form-check-label" for="cb-{i}">{cat}</label>
                    </div>
        """
    html_template += """
                </div>
            </div>
            <div id="news-container">
    """
    for i, (category, articles) in enumerate(data_dict.items()):
        html_template += f"""
                <div class="category-section" id="sec-{i}">
                    <h4 class="category-title">{category}</h4>
                    <div class="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4">
        """
        if not articles:
            html_template += '<div class="col-12 text-muted ps-4">暫時無法取得資料。</div>'
        else:
            for art in articles:
                html_template += f"""
                        <div class="col">
                            <div class="card news-card">
                                <div class="card-body d-flex flex-column">
                                    <a href="{art['link']}" target="_blank" class="news-link mb-3">{art['title']}</a>
                                    <div class="mt-auto d-flex justify-content-between align-items-center">
                                        <span class="badge badge-source p-2 small">{category[:2]}</span>
                                        <span class="text-muted small">{art['date']}</span>
                                    </div>
                                </div>
                            </div>
                        </div>
                """
        html_template += '</div></div>'
    html_template += """
            </div>
        </div>
        <script>
            function syncUI() {
                const cbs = document.querySelectorAll('.cat-cb');
                let allChecked = true;
                cbs.forEach(cb => {
                    const target = document.getElementById(cb.getAttribute('data-target'));
                    if (target) target.style.display = cb.checked ? 'block' : 'none';
                    if (!cb.checked) allChecked = false;
                });
                document.getElementById('selectAll').checked = allChecked;
            }
            function toggleAll(master) {
                document.querySelectorAll('.cat-cb').forEach(cb => { cb.checked = master.checked; });
                syncUI();
            }
        </script>
    </body>
    </html>
    """
    return html_template

# ────────────────────────────────────────────────────────────────
# 4. 啟動入口
# ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # 啟動背景抓取執行緒
    news_thread = threading.Thread(target=fetch_news_data, daemon=True)
    news_thread.start()

    # 啟動 Flask 伺服器
    # Render 會傳入 PORT 環境變數，預設為 10000
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
