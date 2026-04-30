import feedparser
import webbrowser
import os
import time
import requests
import ssl
import urllib3
from datetime import datetime

# ────────────────────────────────────────────────────────────────
# 1. 環境修復與防阻擋配置
# ────────────────────────────────────────────────────────────────

# 隱藏 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

try:
    if hasattr(ssl, '_create_unverified_context'):
        ssl._create_default_https_context = ssl._create_unverified_context
except Exception:
    pass

# RSS 配置：每個類別有多個來源備援
RSS_CONFIG = {
    "📰 即時新聞": [
        "https://news.ltn.com.tw/rss/all.xml",            # 自由時報
        "https://www.cna.com.tw/rss/aall.aspx",          # 中央社
        "https://tw.news.yahoo.com/rss/realtime"         # Yahoo
    ],
    "💰 財經": [
        "https://news.ltn.com.tw/rss/business.xml",       # 自由財經
        "https://udn.com/rssfeed/news/2/FIN",            # 聯合財經
        "https://tw.news.yahoo.com/rss/finance"          # Yahoo 財經
    ],
    "🤖 科技": [
        "https://www.ithome.com.tw/rss",                  # iThome
        "https://technews.tw/rss/",                       # TechNews
        "https://www.bnext.com.tw/rss"                    # 數位時代
    ],
    "🏠 生活": [
        "https://news.ltn.com.tw/rss/life.xml",           # 自由生活
        "https://www.cna.com.tw/rss/alife.aspx",          # 中央社生活
        "https://tw.news.yahoo.com/rss/lifestyle"        # Yahoo 生活
    ]
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
}

# ────────────────────────────────────────────────────────────────
# 2. 核心抓取邏輯
# ────────────────────────────────────────────────────────────────

def fetch_news_data():
    final_data = {}
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 正在同步新聞來源...")
    
    for category, urls in RSS_CONFIG.items():
        articles = []
        for url in urls:
            try:
                # 使用 verify=False 繞過憑證問題，timeout 縮短加速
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
                            print(f"✅ {category}: 成功從 {url[:25]}... 抓取")
                            break 
            except:
                continue
        
        final_data[category] = articles[:12]
    return final_data

def generate_html(data_dict):
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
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
            
            /* 篩選面板樣式 */
            .filter-panel {{ background: white; border-radius: 12px; padding: 15px; margin-bottom: 25px; box-shadow: 0 2px 5px rgba(0,0,0,0.05); }}
            .form-check-input:checked {{ background-color: #0d6efd; border-color: #0d6efd; }}
            
            .category-section {{ margin-bottom: 40px; transition: opacity 0.3s; }}
            .category-title {{ border-left: 6px solid #0d6efd; padding-left: 15px; margin-bottom: 20px; font-weight: bold; color: #333; }}
            .news-card {{ border: none; border-radius: 12px; transition: all 0.2s; height: 100%; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
            .news-card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 15px rgba(0,0,0,0.1); }}
            .news-link {{ font-size: 1.05rem; font-weight: 600; color: #2c3e50; text-decoration: none; line-height: 1.4; display: block; }}
            .news-link:hover {{ color: #0d6efd; }}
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
                    <span class="me-3 fw-bold"><i class="bi bi-filter"></i> 主題篩選：</span>
                    <div class="form-check form-check-inline">
                        <input class="form-check-input" type="checkbox" id="selectAll" checked onclick="toggleAll(this)">
                        <label class="form-check-label fw-bold" for="selectAll">顯示全部</label>
                    </div>
                    <hr class="d-md-none w-100">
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

    # 內容區塊
    for i, (category, articles) in enumerate(data_dict.items()):
        html_template += f"""
                <div class="category-section" id="sec-{i}">
                    <h4 class="category-title">{category}</h4>
                    <div class="row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4">
        """
        
        if not articles:
            html_template += '<div class="col-12 text-muted ps-4">暫時無法取得資料，將於下次更新重試。</div>'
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
            // 控制顯示或隱藏分類
            function syncUI() {
                const cbs = document.querySelectorAll('.cat-cb');
                let allChecked = true;
                cbs.forEach(cb => {
                    const target = document.getElementById(cb.getAttribute('data-target'));
                    if (target) {
                        target.style.display = cb.checked ? 'block' : 'none';
                    }
                    if (!cb.checked) allChecked = false;
                });
                document.getElementById('selectAll').checked = allChecked;
            }

            // 全選按鈕邏輯
            function toggleAll(master) {
                document.querySelectorAll('.cat-cb').forEach(cb => {
                    cb.checked = master.checked;
                });
                syncUI();
            }
        </script>
    </body>
    </html>
    """
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(script_dir, "news.html")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_template)
    return file_path

def main():
    print("🚀 啟動完整整合版 (備援抓取 + 篩選面板)...")
    first_run = True
    while True:
        try:
            data = fetch_news_data()
            path = generate_html(data)
            if first_run:
                webbrowser.open("file://" + path.replace("\\", "/"))
                first_run = False
            time.sleep(600)
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"⚠️ 運行異常: {e}")
            time.sleep(60)

if __name__ == "__main__":
    main()