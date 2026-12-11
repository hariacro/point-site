import http.server, socketserver, urllib.parse, http.cookies, sqlite3, uuid, hashlib, html, os, random, datetime, csv, io

PORT = int(os.environ.get("PORT", 8000))
DB_NAME = "point_site.db"
ADMIN_PASS = os.environ.get("ADMIN_PASS", "admin123")
POSTBACK_TOKEN = os.environ.get("POSTBACK_TOKEN", "SECRET_TOKEN_999")
SESSIONS = {}
CATEGORIES = ["すべて", "クレジットカード", "ショッピング", "アプリ", "無料登録"]

def tag(name, content="", attrs="", single=False):
    a = f" {attrs}" if attrs else ""
    return f"<{name}{a}>" if single else f"<{name}{a}>{content}</{name}>"

def hash_pw(pw):
    return hashlib.sha256(("point_site_salt_2026" + pw).encode("utf-8")).hexdigest()

def init_db():
    conn = sqlite3.connect(DB_NAME); c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, email TEXT, password TEXT, points INTEGER DEFAULT 0, referrer_id INTEGER DEFAULT NULL, last_gacha TEXT DEFAULT '', created_at TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS offers (id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, title TEXT, description TEXT, reward INTEGER, asp_url TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS clicks (click_id TEXT PRIMARY KEY, user_id INTEGER, offer_title TEXT, reward INTEGER, status TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS point_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, reason TEXT, amount INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS exchanges (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, target TEXT, amount INTEGER, status TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS contacts (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT, message TEXT, created_at TEXT)")
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("INSERT OR IGNORE INTO users (id, username, email, password, points, created_at) VALUES (1, 'taro', 'taro@example.com', ?, 1000, ?)", (hash_pw("pass123"), now_str))
    if c.execute("SELECT COUNT(*) FROM offers").fetchone()[0] == 0:
        samples = [
            ('クレジットカード', '年会費無料ゴールドカード', '新規カード発行で高還元！最短5分で審査完了', 5000, '/mock_advertiser?sub_id={click_id}'),
            ('ショッピング', '総合通販サイトでお買い物', 'いつものお買い物でポイント二重取り！', 500, '/mock_advertiser?sub_id={click_id}'),
            ('アプリ', '人気パズルゲーム起動', 'アプリインストール後、チュートリアル完了で達成', 300, '/mock_advertiser?sub_id={click_id}'),
            ('無料登録', '動画配信サービス30日無料体験', '無料トライアル登録完了で即ポイント加算', 1200, '/mock_advertiser?sub_id={click_id}')
        ]
        c.executemany("INSERT INTO offers (category, title, description, reward, asp_url) VALUES (?, ?, ?, ?, ?)", samples)
    conn.commit(); conn.close()
CSS = """
*{box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Meiryo",sans-serif;margin:0;background:#f0f4f8;color:#333;line-height:1.6}
.nav{background:linear-gradient(135deg,#0061ff,#60efff);color:#fff;padding:14px 20px;display:flex;justify-content:space-between;align-items:center;box-shadow:0 2px 8px rgba(0,0,0,0.1);flex-wrap:wrap;gap:10px}
.nav a{color:#fff;text-decoration:none;font-weight:bold}
.nav-links{display:flex;align-items:center;gap:12px;font-size:0.9em}
.container{max-width:900px;margin:20px auto;padding:0 15px;min-height:70vh}
.card{background:#fff;border-radius:12px;padding:20px;margin-bottom:20px;box-shadow:0 4px 12px rgba(0,0,0,0.05)}
.pt-box{background:linear-gradient(135deg,#fff9e6,#fff0cc);border:2px solid #ffd54f;border-radius:12px;padding:18px;margin-bottom:20px}
.pt-num{font-size:1.8em;font-weight:800;color:#e65100}
.btn{display:inline-block;padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:bold;border:none;cursor:pointer;font-size:0.95em;text-align:center}
.btn-green{background:linear-gradient(135deg,#00b09b,#96c93d);color:#fff}
.btn-orange{background:linear-gradient(135deg,#ff8008,#ffc837);color:#fff}
.btn-blue{background:#0061ff;color:#fff}
.btn-gray{background:#e2e8f0;color:#475569}
.tabs{display:flex;gap:8px;overflow-x:auto;padding-bottom:8px;margin-bottom:12px}
.tab{padding:7px 14px;border-radius:20px;text-decoration:none;font-size:0.88em;font-weight:bold;white-space:nowrap}
.tab-active{background:#0061ff;color:#fff}
.tab-inactive{background:#e2e8f0;color:#475569}
.offer-card{background:#fff;border-radius:12px;padding:18px;margin-bottom:14px;box-shadow:0 2px 8px rgba(0,0,0,0.04);display:flex;justify-content:space-between;align-items:center;gap:15px;border-left:5px solid #0061ff}
.offer-right{text-align:right;min-width:130px}
.badge{background:#e0f2fe;color:#0284c7;font-size:0.78em;font-weight:bold;padding:3px 8px;border-radius:6px}
.input{width:100%;padding:10px;border:1px solid #cbd5e1;border-radius:8px;font-size:1em;margin-top:4px}
.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.table-wrap{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:0.88em}
th,td{border:1px solid #e2e8f0;padding:8px;text-align:left}
th{background:#f8fafc}
.footer{background:#1e293b;color:#cbd5e1;text-align:center;padding:24px 15px;margin-top:40px;font-size:0.88em}
.footer a{color:#93c5fd;text-decoration:none;margin:0 10px}
@media(max-width:640px){.offer-card{flex-direction:column;align-items:flex-start}.offer-right{width:100%;display:flex;justify-content:space-between;align-items:center;border-top:1px solid #f1f5f9;padding-top:12px}.grid-2{grid-template-columns:1fr}}
"""
class PointSiteHandler(http.server.BaseHTTPRequestHandler):
    def get_current_user(self):
        ch = self.headers.get("Cookie")
        if not ch: return None
        ck = http.cookies.SimpleCookie(ch)
        uid = SESSIONS.get(ck["session_id"].value) if "session_id" in ck else None
        if not uid: return None
        conn = sqlite3.connect(DB_NAME); c = conn.cursor()
        u = c.execute("SELECT id, username, email, points, referrer_id, last_gacha, created_at FROM users WHERE id = ?", (uid,)).fetchone()
        conn.close(); return u

    def is_admin(self):
        ch = self.headers.get("Cookie")
        if not ch: return False
        ck = http.cookies.SimpleCookie(ch)
        return "admin_auth" in ck and ck["admin_auth"].value == "ok"

    def redirect(self, loc, cookies=None):
        self.send_response(302)
        self.send_header("Location", urllib.parse.quote(loc, safe=":/?=&%#"))
        if cookies:
            for k, v in cookies.items(): self.send_header("Set-Cookie", f"{k}={v}; Path=/; HttpOnly")
        self.end_headers()

    def respond(self, content, status=200):
        self.send_response(status)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(content.encode("utf-8"))

    def layout(self, title, body, user=None):
        meta = tag("meta", "", "charset='UTF-8'", True) + tag("meta", "", "name='viewport' content='width=device-width, initial-scale=1.0'", True)
        unav = f"<span>👤 {html.escape(user[1])} (<b>{user[3]:,}pt</b>)</span><a href='/profile'>会員情報</a><a href='/logout'>ログアウト</a>" if user else "<a href='/login'>ログイン / 新規登録</a>"
        nav = tag("div", tag("a", "💰 ポイ活ナビ", "href='/' style='font-size:1.25em;'") + tag("div", tag("a", "🔧 管理画面", "href='/admin' style='color:#fef08a;'") + unav, "class='nav-links'"), "class='nav'")
        footer = tag("div", tag("div", tag("a", "トップページ", "href='/'") + tag("a", "利用規約", "href='/terms'") + tag("a", "プライバシーポリシー", "href='/privacy'") + tag("a", "お問い合わせ", "href='/contact'")) + tag("p", "© 2026 ポイ活ナビ All Rights Reserved.", "style='margin-top:12px;font-size:0.8em;color:#64748b;'"), "class='footer'")
        return "<!DOCTYPE html>" + tag("html", tag("head", meta + tag("title", title) + tag("style", CSS)) + tag("body", nav + tag("div", body, "class='container'") + footer), "lang='ja'")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path, params, user = parsed.path, urllib.parse.parse_qs(parsed.query), self.get_current_user()
        base_url = f"http://{self.headers.get('Host', f'localhost:{PORT}')}"
        today = datetime.date.today().isoformat()

        if path == "/":
            sel_cat, kw, msg = params.get("cat", ["すべて"])[0], params.get("q", [""])[0].strip(), params.get("msg", [""])[0]
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            query, q_args = "SELECT id, category, title, description, reward FROM offers WHERE 1=1", []
            if sel_cat != "すべて": query += " AND category = ?"; q_args.append(sel_cat)
            if kw: query += " AND (title LIKE ? OR description LIKE ?)"; q_args.extend([f"%{kw}%", f"%{kw}%"])
            query += " ORDER BY id DESC"

            cat_tabs = tag("div", "".join([tag("a", cat, f"href='/?cat={urllib.parse.quote(cat)}' class='tab {'tab-active' if cat==sel_cat else 'tab-inactive'}'") for cat in CATEGORIES]), "class='tabs'")
            search_form = tag("form", tag("div", tag("input", "", f"class='input' name='q' value='{html.escape(kw)}' placeholder='案件名やキーワードで検索...'", True) + tag("button", "検索", "class='btn btn-blue' style='white-space:nowrap;'"), "style='display:flex;gap:8px;'") + tag("input", "", f"type='hidden' name='cat' value='{html.escape(sel_cat)}'", True), "method='GET' action='/'")
            filter_box = tag("div", cat_tabs + search_form, "class='card'")

            offers_html = ""
            for o in c.execute(query, q_args).fetchall():
                badge = tag("span", html.escape(o[1]), "class='badge'")
                btn = tag("a", "ポイントを貯める", f"href='/click?offer_id={o[0]}' class='btn btn-green'") if user else tag("a", "ログインして利用", "href='/login' class='btn btn-gray'")
                left = tag("div", badge + tag("h3", html.escape(o[2]), "style='margin:6px 0;'") + tag("p", html.escape(o[3]), "style='margin:0;color:#64748b;font-size:0.9em;'"))
                right = tag("div", tag("div", f"{o[4]:,} pt", "class='pt-num' style='font-size:1.4em;margin-bottom:6px;'") + btn, "class='offer-right'")
                offers_html += tag("div", left + right, "class='offer-card'")
            if not offers_html: offers_html = tag("div", "条件に一致する案件がありません。", "class='card'")

            alert = tag("div", html.escape(msg), "style='background:#dcfce7;color:#166534;padding:12px;margin-bottom:15px;border-radius:8px;font-weight:bold;'") if msg else ""
            if user:
                gacha_btn = tag("a", "🎰 毎日ガチャを回す (最大50pt)", "href='/gacha' class='btn btn-orange'") if user[5] != today else tag("span", "✅ 本日のガチャはプレイ済み", "style='color:#64748b;font-size:0.9em;font-weight:bold;'")
                clicks = "".join([tag("li", f"[{r[2]}] {html.escape(r[0])} ({r[1]:,}pt)") for r in c.execute("SELECT offer_title, reward, status FROM clicks WHERE user_id = ? ORDER BY rowid DESC LIMIT 10", (user[0],)).fetchall()]) or tag("li", "履歴なし")
                logs = "".join([tag("li", f"{html.escape(l[0])} (+{l[1]:,}pt)") for l in c.execute("SELECT reason, amount FROM point_logs WHERE user_id = ? ORDER BY id DESC LIMIT 10", (user[0],)).fetchall()]) or tag("li", "履歴なし")
                top_row = tag("div", tag("div", f"ようこそ <b>{html.escape(user[1])}</b> さん" + tag("div", f"{user[3]:,} pt", "class='pt-num'")) + tag("div", gacha_btn + " " + tag("a", "🎁 ポイント交換", "href='/exchange' class='btn btn-blue'"), "style='display:flex;gap:8px;flex-wrap:wrap;'"), "style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;'")
                ref_box = tag("div", f"友達紹介URL: <input class='input' style='font-size:0.85em;padding:6px;' readonly value='{base_url}/login?ref={user[0]}'>", "style='margin-top:12px;padding-top:12px;border-top:1px dashed #fcd34d;font-size:0.9em;'")
                user_panel = alert + tag("div", top_row + ref_box, "class='pt-box'")
                history = tag("div", tag("div", tag("h3", "📋 広告利用履歴") + tag("ul", clicks), "class='card'") + tag("div", tag("h3", "✨ ポイント確定履歴") + tag("ul", logs), "class='card'"), "class='grid-2'")
            else:
                user_panel = alert + tag("div", tag("p", "無料会員登録で100ptプレゼント！広告利用でどんどん貯まります。", "style='margin-top:0;font-weight:bold;'") + tag("a", "ログイン / 新規会員登録", "href='/login' class='btn btn-orange'") + " <span style='font-size:0.85em;color:#64748b;'>(テスト: taro / pass123)</span>", "class='pt-box'")
                history = ""
            conn.close()
            self.respond(self.layout("ポイ活ナビ", user_panel + filter_box + offers_html + history, user))
        elif path == "/terms":
            txt = "<h2>📜 利用規約</h2><p>第1条（適用）本規約は、当サイトが提供するポイントサービスの利用条件を定めるものです。</p><p>第2条（会員登録）登録希望者が所定の方法で申請し、当サイトが承認することで利用登録が完了します。</p><p>第3条（ポイントの付与と交換）広告主の成果承認後、所定のポイントを付与します。貯まったポイントは500pt以上から各種ギフト券等へ交換申請が可能です。</p><p>第4条（禁止事項）不正な手段によるポイント獲得、複数アカウントの重複作成、虚偽の登録を禁止します。</p>"
            self.respond(self.layout("利用規約", tag("div", txt, "class='card'"), user))

        elif path == "/privacy":
            txt = "<h2>🔒 プライバシーポリシー</h2><p>1. 個人情報の収集：当サイトは会員登録・ポイント交換・お問い合わせ対応のため、メールアドレス等の情報を取得します。</p><p>2. 利用目的：取得した情報は、サービスの提供、本人確認、不正利用防止、および重要なお知らせの連絡のみに利用します。</p><p>3. 第三者提供の制限：法令に基づく場合を除き、本人の同意なく第三者に個人情報を提供いたしません。</p><p>4. Cookieの使用：当サイトはログイン状態の維持および広告成果の計測（アフィリエイトプログラム）のためにCookieを使用します。</p>"
            self.respond(self.layout("プライバシーポリシー", tag("div", txt, "class='card'"), user))

        elif path == "/contact":
            form = tag("form", tag("p", "お名前（またはログインID）: " + tag("input", "", "class='input' name='name' required", True)) + tag("p", "返信先メールアドレス: " + tag("input", "", "class='input' type='email' name='email' required", True)) + tag("p", "お問い合わせ内容: " + tag("textarea", "", "class='input' name='message' rows='5' required"), True) + tag("button", "送信する", "class='btn btn-blue'"), "method='POST' action='/contact'")
            self.respond(self.layout("お問い合わせ", tag("div", tag("h2", "✉️ お問い合わせ") + tag("p", "広告の反映漏れやサービスに関するご質問はこちらからお送りください。") + form, "class='card'"), user))

        elif path == "/gacha":
            if not user: return self.redirect("/login")
            if user[5] == today: return self.redirect("/?msg=" + urllib.parse.quote("本日はすでにガチャを回しています！"))
            win = random.choices([1, 5, 10, 50], weights=[60, 25, 12, 3])[0]
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            c.execute("UPDATE users SET points = points + ?, last_gacha = ? WHERE id = ?", (win, today, user[0]))
            c.execute("INSERT INTO point_logs (user_id, reason, amount) VALUES (?, '毎日ログインガチャ', ?)", (user[0], win))
            conn.commit(); conn.close()
            self.redirect("/?msg=" + urllib.parse.quote(f"🎉 ガチャ結果：{win}pt 当選しました！"))

        elif path == "/profile":
            if not user: return self.redirect("/login")
            form = tag("form", tag("p", f"ログインID: <b>{html.escape(user[1])}</b> / 登録日時: {html.escape(user[6] or '')}") + tag("p", "メールアドレス: " + tag("input", "", f"class='input' type='email' name='email' value='{html.escape(user[2] or '')}' required", True)) + tag("button", "変更を保存", "class='btn btn-blue'"), "method='POST' action='/profile'")
            self.respond(self.layout("会員情報", tag("div", tag("h2", "⚙️ 会員情報の確認・編集") + form, "class='card'"), user))

        elif path == "/login":
            ref_id = params.get("ref", [""])[0]
            f1 = tag("form", tag("h3", "🔑 ログイン") + tag("p", "ログインID: " + tag("input", "", "class='input' name='username' value='taro'", True)) + tag("p", "パスワード: " + tag("input", "", "class='input' type='password' name='password' value='pass123'", True)) + tag("button", "ログイン", "class='btn btn-blue'"), "method='POST' action='/login' class='card'")
            f2 = tag("form", tag("h3", "✨ 新規会員登録") + tag("input", "", f"type='hidden' name='ref' value='{html.escape(ref_id)}'", True) + tag("p", "ログインID: " + tag("input", "", "class='input' name='username' required", True)) + tag("p", "メールアドレス: " + tag("input", "", "class='input' type='email' name='email' required", True)) + tag("p", "パスワード: " + tag("input", "", "class='input' type='password' name='password' required", True)) + tag("p", "<small>登録することで<a href='/terms' target='_blank'>利用規約</a>に同意したものとみなされます。</small>") + tag("button", "新規登録する", "class='btn btn-orange'"), "method='POST' action='/register' class='card'")
            self.respond(self.layout("認証", tag("div", f1 + f2, "class='grid-2'"), user))

        elif path == "/logout": self.redirect("/", {"session_id": ""})
        elif path == "/click":
            if not user: return self.redirect("/login")
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            offer = c.execute("SELECT title, reward, asp_url FROM offers WHERE id = ?", (params.get("offer_id", [0])[0],)).fetchone()
            if not offer: conn.close(); return self.redirect("/")
            cid = str(uuid.uuid4())
            c.execute("INSERT INTO clicks VALUES (?, ?, ?, ?, '判定中')", (cid, user[0], offer[0], offer[1]))
            conn.commit(); conn.close()
            self.redirect(offer[2].replace("{click_id}", cid))

        elif path == "/mock_advertiser":
            sub_id = params.get("sub_id", [""])[0]
            pb = f"/postback?token={POSTBACK_TOKEN}&sub_id={sub_id}&status=approved"
            self.respond(self.layout("広告主", tag("div", tag("h2", "広告主デモページ") + tag("a", "✅ 申込完了（成果通知を送る）", f"href='{pb}' class='btn btn-green'"), "class='card'"), user))

        elif path == "/postback":
            if params.get("token", [""])[0] != POSTBACK_TOKEN: return self.respond("Forbidden", 403)
            sub_id = params.get("sub_id", [""])[0]
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            rec = c.execute("SELECT user_id, offer_title, reward, status FROM clicks WHERE click_id = ?", (sub_id,)).fetchone()
            if rec and rec[3] == "判定中":
                c.execute("UPDATE clicks SET status = '確定' WHERE click_id = ?", (sub_id,))
                c.execute("UPDATE users SET points = points + ? WHERE id = ?", (rec[2], rec[0]))
                c.execute("INSERT INTO point_logs (user_id, reason, amount) VALUES (?, ?, ?)", (rec[0], f"達成: {rec[1]}", rec[2]))
                ref = c.execute("SELECT referrer_id FROM users WHERE id = ?", (rec[0],)).fetchone()
                if ref and ref[0]:
                    bonus = int(rec[2] * 0.1)
                    if bonus > 0:
                        c.execute("UPDATE users SET points = points + ? WHERE id = ?", (bonus, ref[0]))
                        c.execute("INSERT INTO point_logs (user_id, reason, amount) VALUES (?, '紹介ダウン報酬', ?)", (ref[0], bonus))
                conn.commit()
            conn.close()
            self.respond(self.layout("完了", tag("div", tag("h2", "🎉 ポイント加算完了！") + tag("a", "トップへ戻る", "href='/' class='btn btn-blue'"), "class='card'"), user))

        elif path == "/exchange":
            if not user: return self.redirect("/login")
            form = tag("form", tag("p", "交換先: " + tag("input", "", "class='input' name='target' value='Amazonギフト券'", True)) + tag("p", "交換ポイント (500pt〜): " + tag("input", "", "class='input' type='number' name='amount' value='500'", True)) + tag("button", "交換を申請する", "class='btn btn-green'"), "method='POST' action='/exchange'")
            self.respond(self.layout("交換", tag("div", tag("h2", f"🎁 ポイント交換 (保有: {user[3]:,}pt)") + form, "class='card'"), user))

        elif path == "/admin":
            if not self.is_admin():
                return self.respond(self.layout("管理認証", tag("form", tag("h2", "管理画面ログイン") + tag("p", "管理者パスワード: " + tag("input", "", "class='input' type='password' name='password' value='admin123'", True)) + tag("button", "認証", "class='btn btn-blue'"), "method='POST' action='/admin_login' class='card'"), user))
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            u_rows = ""
            for u in c.execute("SELECT id, username, email, points, created_at FROM users ORDER BY id DESC").fetchall():
                pt_form = tag("form", tag("input", "", f"type='hidden' name='user_id' value='{u[0]}'", True) + tag("input", "", "type='number' name='delta' placeholder='例: 100' style='width:80px;padding:4px;'", True) + tag("button", "反映", "class='btn btn-blue' style='padding:4px 8px;font-size:0.8em;'"), "method='POST' action='/admin/adjust_points' style='display:flex;gap:4px;'")
                u_rows += tag("tr", tag("td", str(u[0])) + tag("td", html.escape(u[1])) + tag("td", html.escape(u[2] or "")) + tag("td", f"<b>{u[3]:,}pt</b>") + tag("td", html.escape(u[4] or "")) + tag("td", pt_form))
            u_table = tag("div", tag("table", tag("tr", tag("th", "ID") + tag("th", "ログインID") + tag("th", "メールアドレス") + tag("th", "保有pt") + tag("th", "登録日時") + tag("th", "手動pt調整")) + u_rows), "class='table-wrap'")
            offers = "".join([tag("div", f"[{o[1]}] {o[2]} (<b>{o[4]:,}pt</b>)", "style='padding:6px 0;border-bottom:1px solid #eee;'") for o in c.execute("SELECT id, category, title, description, reward FROM offers").fetchall()])
            exs = "".join([tag("div", f"ID:{e[0]} 会員ID:{e[1]} {e[2]} {e[3]:,}pt [{e[4]}] " + (tag("a", "承認する", f"href='/admin/approve_exchange?id={e[0]}' class='btn btn-green' style='padding:3px 8px;font-size:0.8em;'") if e[4]=="申請中" else ""), "style='padding:6px 0;border-bottom:1px solid #eee;'") for e in c.execute("SELECT id, user_id, target, amount, status FROM exchanges").fetchall()])
            msgs = "".join([tag("div", f"[{m[4]}] <b>{html.escape(m[1])}</b> ({html.escape(m[2])}): {html.escape(m[3])}", "style='padding:8px 0;border-bottom:1px solid #eee;'") for m in c.execute("SELECT id, name, email, message, created_at FROM contacts ORDER BY id DESC").fetchall()])
            conn.close()
            opts = "".join([tag("option", cat, f"value='{cat}'") for cat in CATEGORIES[1:]])
            add = tag("form", tag("p", "カテゴリ: " + tag("select", opts, "class='input' name='category'")) + tag("p", "案件名: " + tag("input", "", "class='input' name='title' required", True)) + tag("p", "説明: " + tag("input", "", "class='input' name='description' required", True)) + tag("p", "報酬pt: " + tag("input", "", "class='input' type='number' name='reward' required", True)) + tag("p", "遷移URL: " + tag("input", "", "class='input' name='asp_url' value='/mock_advertiser?sub_id={click_id}' required", True)) + tag("button", "案件を追加", "class='btn btn-green'"), "method='POST' action='/admin/add_offer'")
            csv_btn = tag("a", "📥 CSVダウンロード", "href='/admin/users_csv' class='btn btn-blue' style='padding:5px 10px;font-size:0.8em;'")
            self.respond(self.layout("管理画面", tag("div", tag("h3", "👥 会員管理一覧 " + csv_btn) + u_table, "class='card'") + tag("div", tag("h3", "✉️ お問い合わせ受信一覧") + (msgs or "受信なし"), "class='card'") + tag("div", tag("h3", "➕ 新規案件追加") + add, "class='card'") + tag("div", tag("h3", "📋 登録済み案件") + offers, "class='card'") + tag("div", tag("h3", "🎁 交換申請一覧") + (exs or "申請なし"), "class='card'"), user))
        elif path == "/admin/users_csv" and self.is_admin():
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            rows = c.execute("SELECT id, username, email, points, created_at FROM users").fetchall()
            conn.close()
            out = io.StringIO(); w = csv.writer(out)
            w.writerow(["ID", "ログインID", "メールアドレス", "保有ポイント", "登録日時"]); w.writerows(rows)
            self.send_response(200); self.send_header("Content-Type", "text/csv; charset=utf-8-sig"); self.send_header("Content-Disposition", "attachment; filename=users.csv"); self.end_headers()
            self.wfile.write(out.getvalue().encode("utf-8-sig"))

        elif path == "/admin/approve_exchange" and self.is_admin():
            conn = sqlite3.connect(DB_NAME); c = conn.cursor()
            c.execute("UPDATE exchanges SET status = '完了' WHERE id = ?", (params.get("id", [0])[0],))
            conn.commit(); conn.close(); self.redirect("/admin")

    def do_POST(self):
        data = urllib.parse.parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        user = self.get_current_user()
        conn = sqlite3.connect(DB_NAME); c = conn.cursor()
        if self.path == "/login":
            row = c.execute("SELECT id FROM users WHERE username = ? AND password = ?", (data.get("username", [""])[0], hash_pw(data.get("password", [""])[0]))).fetchone()
            if row: sid = str(uuid.uuid4()); SESSIONS[sid] = row[0]; conn.close(); return self.redirect("/", {"session_id": sid})
            conn.close(); return self.redirect("/login")
        elif self.path == "/register":
            u, em, p, r = data.get("username", [""])[0], data.get("email", [""])[0], data.get("password", [""])[0], data.get("ref", [""])[0]
            ref_id = int(r) if r.isdigit() else None
            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            c.execute("INSERT INTO users (username, email, password, points, referrer_id, created_at) VALUES (?, ?, ?, 100, ?, ?)", (u, em, hash_pw(p), ref_id, now_str))
            uid = c.lastrowid
            if ref_id: c.execute("UPDATE users SET points = points + 300 WHERE id = ?", (ref_id,))
            conn.commit(); sid = str(uuid.uuid4()); SESSIONS[sid] = uid; conn.close()
            return self.redirect("/", {"session_id": sid})
        elif self.path == "/contact":
            now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
            c.execute("INSERT INTO contacts (name, email, message, created_at) VALUES (?, ?, ?, ?)", (data.get("name", [""])[0], data.get("email", [""])[0], data.get("message", [""])[0], now_str))
            conn.commit(); conn.close()
            return self.redirect("/?msg=" + urllib.parse.quote("お問い合わせを送信しました。ありがとうございます。"))
        elif self.path == "/profile" and user:
            c.execute("UPDATE users SET email = ? WHERE id = ?", (data.get("email", [""])[0], user[0]))
            conn.commit(); conn.close()
            return self.redirect("/?msg=" + urllib.parse.quote("会員情報を更新しました。"))
        elif self.path == "/exchange" and user:
            amt = int(data.get("amount", [0])[0])
            if 500 <= amt <= user[3]:
                c.execute("UPDATE users SET points = points - ? WHERE id = ?", (amt, user[0]))
                c.execute("INSERT INTO exchanges (user_id, target, amount, status) VALUES (?, ?, ?, '申請中')", (user[0], data.get("target", [""])[0], amt))
                conn.commit()
            conn.close(); return self.redirect("/")
        elif self.path == "/admin_login":
            conn.close(); return self.redirect("/admin", {"admin_auth": "ok"} if data.get("password", [""])[0] == ADMIN_PASS else None)
        elif self.path == "/admin/adjust_points" and self.is_admin():
            uid, delta = int(data.get("user_id", [0])[0]), int(data.get("delta", [0])[0])
            c.execute("UPDATE users SET points = points + ? WHERE id = ?", (delta, uid))
            c.execute("INSERT INTO point_logs (user_id, reason, amount) VALUES (?, '管理者によるポイント調整', ?)", (uid, delta))
            conn.commit(); conn.close(); return self.redirect("/admin")
        elif self.path == "/admin/add_offer" and self.is_admin():
            c.execute("INSERT INTO offers (category, title, description, reward, asp_url) VALUES (?, ?, ?, ?, ?)", (data.get("category", ["その他"])[0], data.get("title", [""])[0], data.get("description", [""])[0], int(data.get("reward", [0])[0]), data.get("asp_url", [""])[0]))
            conn.commit(); conn.close(); return self.redirect("/admin")

if __name__ == "__main__":
    init_db()
    print(f"サーバー起動: http://localhost:{PORT}")
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), PointSiteHandler) as httpd:
        httpd.serve_forever()
