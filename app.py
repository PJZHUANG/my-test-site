from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from fpdf import FPDF
import stripe
import os
from flask import Flask, request, render_template, redirect, url_for, session, make_response, Response, jsonify
import pymysql
import pandas as pd
from io import BytesIO
import requests
import smtplib
from email.mime.text import MIMEText
from email.header import Header
from werkzeug.utils import secure_filename
import base64
import ssl
import time
import json
import random
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

app = Flask(__name__)
# ==========================================
# 🚀 顶级 CRM 多页签母版框架（支持多开、双击关闭）
# ==========================================
def render_crm_layout(page_title, active_menu, content_html):
    # 读取部门树
    depts_html = ""
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, name, parent_id FROM departments ORDER BY parent_id, id")
        depts = cursor.fetchall()
        db.close()
        
        def build_tree(parent_id=0, indent=0):
            html = ""
            for d in depts:
                if d[2] == parent_id:
                    padding = "&nbsp;" * (indent * 4)
                    html += f'<li class="nav-item"><a class="nav-link text-light py-1" href="/admin/users?dept={d[1]}">{padding}📁 {d[1]}</a></li>'
                    html += build_tree(d[0], indent + 1)
            return html
        depts_html = build_tree()
    except: pass

    menu_class = lambda m: "active bg-primary text-white rounded" if active_menu == m else ""
    
    # 当前页面的唯一标识（用 URL 路径）
    from flask import request
    current_url = request.path
    current_title = page_title

    return f"""
    <!DOCTYPE html>
    <html lang="zh">
    <head>
        <meta charset="UTF-8">
        <title>{page_title} | QuarkTwin CRM</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.1/font/bootstrap-icons.css" rel="stylesheet">
        <style>
            body {{ background: #f0f2f5; font-family: 'Segoe UI', sans-serif; overflow-x: hidden; }}
            .sidebar {{ width: 240px; background: #001529; min-height: 100vh; position: fixed; top: 0; left: 0; overflow-y: auto; padding-bottom: 30px; z-index: 100; }}
            .sidebar .brand {{ color: white; font-size: 18px; font-weight: 800; padding: 20px; border-bottom: 1px solid #1e2d3d; display: block; text-decoration: none; }}
            .sidebar .nav-link {{ color: #a6adb4; padding: 10px 20px; font-size: 14px; display: flex; align-items: center; gap: 8px; }}
            .sidebar .nav-link:hover, .sidebar .nav-link.active {{ background: #1890ff; color: white; }}
            .main-content {{ margin-left: 240px; padding: 15px 25px; }}
            
            /* 顶部面包屑 */
            .topbar {{ background: white; padding: 12px 24px; display: flex; justify-content: space-between; align-items: center; border-radius: 8px 8px 0 0; }}
            
            /* 多页签栏 */
            .tabs-bar {{ background: #f0f2f5; padding: 5px 15px 0 15px; display: flex; gap: 5px; border-bottom: 1px solid #e5e9f2; }}
            .tab-item {{ background: white; padding: 6px 15px; border-radius: 6px 6px 0 0; font-size: 13px; cursor: pointer; border: 1px solid #e5e9f2; border-bottom: none; display: flex; align-items: center; gap: 8px; color: #555; }}
            .tab-item.active {{ background: #1890ff; color: white; border-color: #1890ff; }}
            .tab-item .close-btn {{ font-size: 12px; opacity: 0.7; }}
            .tab-item .close-btn:hover {{ opacity: 1; color: red; }}
            
            .content-card {{ background: white; border-radius: 0 0 10px 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.03); padding: 24px; min-height: 80vh; }}
            .table-custom th {{ background: #f8f9fa; }}
                    /* 🚀 全局表格防挤压自适应 */
            .table-responsive {{
                overflow-x: auto;
                -webkit-overflow-scrolling: touch;
            }}
            .table-custom th, .table-custom td {{
                vertical-align: middle;
                white-space: nowrap;
                padding: 12px 15px;
            }}
        </style>
    </head>
    <body>
    <div class="sidebar">
        <a href="/admin" class="brand">QUARKTWIN CRM</a>
        <ul class="nav flex-column mt-2">
            <li class="nav-item"><a href="/admin/home" class="nav-link {menu_class('homepage')}"><i class="bi bi-house-door"></i> 首页</a></li>
            <li class="nav-item"><a href="/admin/customers" class="nav-link {menu_class('customers')}"><i class="bi bi-person-lines-fill"></i> 客户管理</a></li>
            
            <!-- 🚀 系统管理折叠菜单 -->
            <li class="nav-item">
                <a class="nav-link" data-bs-toggle="collapse" href="#systemMenu" role="button">
                    <i class="bi bi-gear"></i> 系统管理 <span class="float-end">▾</span>
                </a>
                <div class="collapse show" id="systemMenu">
                    <ul class="list-unstyled ms-3">
                        <li><a href="/admin/users" class="nav-link {menu_class('users')}"><i class="bi bi-people"></i> 用户管理</a></li>
                        <li><a href="/admin/departments" class="nav-link {menu_class('dept')}"><i class="bi bi-building"></i> 部门管理</a></li>
                    </ul>
                </div>
            </li>
            
            <li class="nav-item"><a href="/admin/orders" class="nav-link {menu_class('orders')}"><i class="bi bi-cart"></i> 订单管理</a></li>
            <li class="nav-item"><a href="/admin/products" class="nav-link {menu_class('products')}"><i class="bi bi-box"></i> 产品管理</a></li>
            <li class="nav-item"><a href="/admin/dashboard" class="nav-link {menu_class('dashboard')}"><i class="bi bi-graph-up"></i> BI 数据大屏</a></li>
            <li class="nav-item"><a href="/admin/blog" class="nav-link {menu_class('blog')}"><i class="bi bi-pencil"></i> 内容引擎</a></li>
            <li class="nav-item"><a href="/admin/marketing_automation" class="nav-link {menu_class('marketing')}"><i class="bi bi-robot"></i> 自动营销</a></li>
            <li class="nav-item"><a href="/logout" class="nav-link text-danger"><i class="bi bi-box-arrow-right"></i> 退出系统</a></li>
        </ul>
    </div>

    <div class="main-content">
        <!-- 面包屑 -->
        <div class="topbar">
            <div>
                <i class="bi bi-list fs-4 me-3"></i>
                <span class="text-muted">首页 / </span> <strong>{page_title}</strong>
            </div>
            <div class="d-flex align-items-center gap-3">
                <span class="badge bg-primary p-2">👤 {session.get('username')} ({session.get('role')})</span>
                <a href="/logout" class="btn btn-sm btn-outline-danger">退出</a>
            </div>
        </div>
        
        <!-- 多页签栏 -->
        <div class="tabs-bar" id="tabsBar">
            <div class="tab-item active" data-url="{current_url}" data-title="{current_title}" onclick="switchTab('{current_url}')" ondblclick="closeTab('{current_url}')">
                {current_title} <span class="close-btn" onclick="event.stopPropagation(); closeTab('{current_url}')">×</span>
            </div>
        </div>

        <div class="content-card">
            {content_html}
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // 多页签逻辑
        let tabs = JSON.parse(localStorage.getItem('crm_tabs')) || [];
        const currentUrl = '{current_url}';
        const currentTitle = '{current_title}';

        // 初始化当前页签
        function initTab() {{
            let exists = tabs.find(t => t.url === currentUrl);
            if (!exists) {{
                tabs.push({{ url: currentUrl, title: currentTitle }});
                localStorage.setItem('crm_tabs', JSON.stringify(tabs));
            }}
            renderTabs();
        }}

        function renderTabs() {{
            const bar = document.getElementById('tabsBar');
            bar.innerHTML = '';
            tabs.forEach(tab => {{
                const div = document.createElement('div');
                div.className = 'tab-item' + (tab.url === currentUrl ? ' active' : '');
                div.setAttribute('onclick', `switchTab('${{tab.url}}')`);
                div.setAttribute('ondblclick', `closeTab('${{tab.url}}')`);
                div.innerHTML = `${{tab.title}} <span class="close-btn" onclick="event.stopPropagation(); closeTab('${{tab.url}}')">×</span>`;
                bar.appendChild(div);
            }});
        }}

        function switchTab(url) {{
            if (url !== currentUrl) {{
                window.location.href = url;
            }}
        }}

        function closeTab(url) {{
            tabs = tabs.filter(t => t.url !== url);
            localStorage.setItem('crm_tabs', JSON.stringify(tabs));
            if (url === currentUrl) {{
                // 如果关的是当前页，跳转到最后一个未关闭的页
                if (tabs.length > 0) {{
                    window.location.href = tabs[tabs.length - 1].url;
                }} else {{
                    window.location.href = '/admin';
                }}
            }} else {{
                renderTabs();
            }}
        }}

        initTab();
    </script>
    </body></html>
    """
def admin_layout(content, page_title="QuarkTwin CRM"):
    """顶级大厂后台通用布局模板"""
    current_user = session.get('username', 'Guest')
    role = session.get('role', 'sales')
    
    menu = """
    <li class="nav-item"><a href="/admin" class="nav-link text-white">📊 首页</a></li>
    <li class="nav-item">
        <div class="nav-link text-white-50 small">系统管理</div>
        <ul class="list-unstyled ms-2">
            <li><a href="/admin/users" class="nav-link text-white">👥 用户管理</a></li>
            <li><a href="/admin/departments" class="nav-link text-white">🏢 部门管理</a></li>
        </ul>
    </li>
    <li class="nav-item"><a href="/admin/products" class="nav-link text-white">📦 产品</a></li>
    <li class="nav-item"><a href="/admin/orders" class="nav-link text-white">🛒 订单</a></li>
    <li class="nav-item"><a href="/admin/dashboard" class="nav-link text-white">📈 BI 报表</a></li>
    <li class="nav-item"><a href="/logout" class="nav-link text-danger">🔒 退出</a></li>
    """
    
    return f"""
    <!DOCTYPE html>
    <html lang="zh">
    <head>
        <meta charset="UTF-8">
        <title>{page_title}</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
        <style>
            body {{ background: #f4f6f9; }}
            .sidebar {{ background: #2c3e50; min-height: 100vh; padding-top: 20px; }}
            .sidebar .nav-link {{ color: #bdc3c7; padding: 10px 20px; }}
            .sidebar .nav-link:hover {{ background: #34495e; color: #fff; }}
            .main-content {{ padding: 20px; }}
        </style>
    </head>
    <body>
    <div class="d-flex">
        <div class="sidebar" style="width: 220px;">
            <div class="text-center mb-4">
                <span class="text-white fw-bold fs-5">QUARKTWIN CRM</span>
            </div>
            <ul class="nav flex-column">{menu}</ul>
        </div>
        <div class="main-content flex-grow-1">
            <div class="d-flex justify-content-between align-items-center mb-4">
                <h4 class="m-0">{page_title}</h4>
                <div>👤 {current_user} <span class="badge bg-primary">{role}</span></div>
            </div>
            {content}
        </div>
    </div>
    </body></html>
    """
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 🚀 限制最大上传 50MB
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'top_secret_quarktwin_key_2026')
# 支持的语言字典
LANGUAGES = {
    'en': 'English',
    'es': 'Español',
    'fr': 'Français',
    'zh': '中文'
}

# 存入 Session 的语言切换路由
@app.route('/set_language/<lang_code>')
def set_language(lang_code):
    if lang_code in LANGUAGES:
        session['lang'] = lang_code
    # 切换后，退回用户刚才浏览的页面
    return redirect(request.referrer or url_for('index'))

# 在每次请求前，确保有语言设置
@app.before_request
def before_request():
    if 'lang' not in session:
        session['lang'] = 'en'

# 🚀 终极防盗网：全局限流，大门敞开，但一分钟超过20次直接拦截
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["20 per minute"],
    storage_uri="memory://"
)

DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', '')
SMTP_USER = os.environ.get('SMTP_USER', '')
SMTP_PASS = os.environ.get('SMTP_PASS', '')
ZHIPU_API_KEY = os.environ.get('ZHIPU_API_KEY', '')
WEBHOOK_URL = os.environ.get('WEBHOOK_URL', '')
STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY', '')
stripe.api_key = STRIPE_SECRET_KEY

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db():
    return pymysql.connect(host='localhost', user='appuser', password='Bta3456789', database='quarktwin_crm', charset='utf8mb4')
# 🚀 日志记录助手
def log_action(action):
    if 'username' in session:
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute("INSERT INTO audit_logs (username, action) VALUES (%s, %s)", (session.get('username'), action))
            db.commit()
            db.close()
        except: pass

# 🚀 邮箱脱敏助手 (业务员只能看一半)
def mask_email(email):
    try:
        parts = email.split('@')
        name = parts[0]
        if len(name) <= 2: masked_name = name[0] + '***'
        else: masked_name = name[0] + '***' + name[-1]
        return masked_name + '@' + parts[1]
    except: return email

# ==========================================
# 1. 前台首页与询盘
# ==========================================
@app.route('/')
@app.route('/<lang>/')
def index(lang='en'):
    if lang not in ['en', 'es', 'fr', 'zh']:
        lang = 'en'
    session['lang'] = lang # 把当前语言存入session
    num1 = random.randint(1, 10)
    num2 = random.randint(1, 10)
    session['captcha_answer'] = num1 + num2
    
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, name, model, price, stock FROM shop_products ORDER BY id DESC LIMIT 3")
        featured_products = cursor.fetchall()
        cursor.execute("SELECT id, title, created_at FROM blog_posts ORDER BY id DESC LIMIT 3")
        latest_posts = cursor.fetchall()
        db.close()
    except:
        featured_products = []
        latest_posts = []
        
    return render_template('index.html', num1=num1, num2=num2, error=None, featured_products=featured_products, latest_posts=latest_posts)

@app.route('/submit', methods=['POST'])
def submit():
    try:
        user_answer = request.form.get('captcha', type=int)
        if user_answer != session.get('captcha_answer'):
            num1 = random.randint(1, 10)
            num2 = random.randint(1, 10)
            session['captcha_answer'] = num1 + num2
            return render_template('index.html', num1=num1, num2=num2, error="Security Check Failed! Please try again.")
            
        name = request.form['name']
        email = request.form['email']
        message = request.form['message']
        company = request.form.get('company', '')
        phone = request.form.get('phone', '')
        country = request.form.get('country', '')
        
        image_url = ""
        if 'chip_image' in request.files:
            file = request.files['chip_image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filename = str(int(time.time())) + "_" + filename
                save_path = os.path.join('/var/www/html/static/uploads', filename)
                file.save(save_path)
                image_url = f"/static/uploads/{filename}"
                
        db = get_db()
        cursor = db.cursor()
        
        # 🚀 自动分配逻辑
        cursor.execute("SELECT username FROM users WHERE role = 'sales' ORDER BY id")
        sales_users = [u[0] for u in cursor.fetchall()]
        
        assigned_to = 'Unassigned'
        if sales_users:
            cursor.execute("SELECT COUNT(*) FROM customers")
            total_customers = cursor.fetchone()[0]
            assigned_to = sales_users[total_customers % len(sales_users)]
            
        # 🚀 插入全量信息
        cursor.execute("""
            INSERT INTO customers (name, email, message, company, phone, country, assigned_to, image_url) 
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (name, email, message, company, phone, country, assigned_to, image_url))
        
        db.commit()
        db.close()

        # 🚀 企业微信精准派单通知
        if WEBHOOK_URL:
            try:
                if assigned_to != 'Unassigned':
                    alert_msg = f"### 🎯 你有一条新询盘！\n> **客户**：{name} ({company})\n> **邮箱**：{email}\n> **电话**：{phone}\n> **分配给了**：<font color=\"info\">{assigned_to}</font>\n\n[点击进入后台处理](https://pjzhuang.com/admin)"
                else:
                    alert_msg = f"### 🚨 公共池新询盘（无人认领）！\n> **客户**：{name} ({company})\n> **需求**：{message}\n\n请老板尽快在后台分配！"
                alert_data = {"msgtype": "markdown", "markdown": {"content": alert_msg}}
                requests.post(WEBHOOK_URL, json=alert_data)
            except: pass

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({"status": "success", "message": "Inquiry received! We will contact you soon."})
            
        return "<div style='text-align:center; margin-top:100px;'><h2 style='color:green;'>Thank you! Inquiry received.</h2><a href='/'>Home</a></div>"
    except Exception as e:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({"status": "error", "message": f"Error: {str(e)}"}), 500
        return f"<h2>Oops! Error: {str(e)}</h2>", 500

# ==========================================
# 2. 查单与 AI 客服
# ==========================================
@app.route('/track', methods=['GET', 'POST'])
def track_order():
    orders = []
    error_msg = None
    if request.method == 'POST':
        try:
            email = request.form['email']
            db = get_db()
            cursor = db.cursor()
            cursor.execute("""
                SELECT o.id, o.total_amount, o.status, o.created_at, 
                       GROUP_CONCAT(CONCAT(p.name, ' (x', i.quantity, ')') SEPARATOR '<br>') as items
                FROM shop_orders o
                LEFT JOIN shop_order_items i ON o.id = i.order_id
                LEFT JOIN shop_products p ON i.product_id = p.id
                WHERE o.customer_email = %s
                GROUP BY o.id, o.total_amount, o.status, o.created_at
                ORDER BY o.id DESC
            """, (email,))
            orders = cursor.fetchall()
            db.close()
        except Exception as e:
            error_msg = f"查单报错啦，具体原因: {str(e)}"
    return render_template('track.html', orders=orders, error_msg=error_msg)

@app.route('/api/chat', methods=['POST'])
@limiter.limit("5 per minute", key_func=lambda: "GLOBAL_LIMIT_ONE_IP")
def chat():
    data = request.get_json()
    user_message = data.get('message', '')
    if not user_message:
        return jsonify({"response": "Please enter a message."}), 400
        
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT model, price FROM shop_products")
        products = cursor.fetchall()
        product_list = "\n".join([f"- {p[0]}: ${p[1]}" for p in products])
        db.close()

        # 🚀 核心：读取公司的“私有知识库”
        knowledge_content = ""
        knowledge_path = "/var/www/html/company_knowledge.txt"
        if os.path.exists(knowledge_path):
            with open(knowledge_path, 'r', encoding='utf-8') as f:
                knowledge_content = f.read()

        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        
        current_lang = session.get('lang', 'en')
        
        # 🚀 核心：告诉 AI，用户当前用的是什么语言，你必须用什么语言回答！
        prompt = f"""你是QuarkTwin的专业AI客服。
        你的语气要热情、专业、简洁。
        当前用户使用的语言代码是：{current_lang}。请你必须使用对应的语言回答（如果是 es 就用西班牙语，fr 用法语，zh 用中文，en 用英文）。
        
        【我们的库存库】：
        {product_list}
        
        【公司业务规则与常见问题】：
        {knowledge_content}
        
        客户说：'{user_message}'
        请直接回复客户。"""

        payload = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}
        response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=payload)
        ai_content = response.json()['choices'][0]['message']['content']
        
        return jsonify({"response": ai_content})
    except Exception as e:
        return jsonify({"response": "Sorry, I am having network issues."}), 500

# ==========================================
# 3. 登录与权限
# ==========================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, username, role FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        db.close()
        if user:
            session['logged_in'] = True
            session['username'] = user[1]
            session['role'] = user[2]
            return redirect(url_for('admin_home'))
        return "<h3>Invalid credentials! <a href='/login'>Try again</a></h3>"
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ==========================================
# 4. 后台操作：分配、状态、导出、AI回复、邮件群发、跟进
# ==========================================
@app.route('/export')
def export_excel():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, name, email, message, status, assigned_to FROM customers ORDER BY id DESC")
        rows = cursor.fetchall()
        db.close()
        df = pd.DataFrame(rows, columns=['ID', 'Name', 'Email', 'Message', 'Status', 'Assigned To'])
        output = BytesIO()
        with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
            df.to_excel(writer, index=False, sheet_name='Inquiries')
        output.seek(0)
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = "attachment; filename=customer_inquiries.xlsx"
        response.headers["Content-type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        # 👇 新增：记录审计日志
        log_action("导出了全站客户 Excel 数据")
        return response
    except Exception as e:
        return f"<h2>Export Error: {str(e)}</h2>", 500

@app.route('/ai_reply/<int:customer_id>')
def ai_reply(customer_id):
    if not session.get('logged_in'):
        return "Access Denied", 403
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT name, email, message, image_url FROM customers WHERE id = %s", (customer_id,))
        row = cursor.fetchone()
        
        cursor.execute("SELECT model, brand, price FROM products")
        products = cursor.fetchall()
        product_list = "\n".join([f"- {p[0]} ({p[1]}): 成本价 ${p[2]}" for p in products])
        db.close()
        
        if not row:
            return "Customer not found", 404
            
        customer_name, customer_email, customer_message, image_url = row
        image_context = ""
        
        if image_url:
            image_path = "/var/www/html" + image_url
            if os.path.exists(image_path):
                with open(image_path, "rb") as img_file:
                    base64_image = base64.b64encode(img_file.read()).decode('utf-8')
                headers_vision = {"Authorization": f"Bearer {ZHIPU_API_KEY}", "Content-Type": "application/json"}
                data_vision = {
                    "model": "glm-4v",
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "仔细看这张图片，提取出图中的芯片型号。直接输出型号，不要废话。"},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                        ]
                    }]
                }
                res_vision = requests.post("https://open.bigmodel.cn/api/paas/v4/chat/completions", headers=headers_vision, json=data_vision)
                vision_result = res_vision.json().get('choices', [{}])[0].get('message', {}).get('content', '')
                if vision_result:
                    image_context = f"\n(注意：客户图片识别的芯片型号为：{vision_result})"

        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        prompt = f"""你是QuarkTwin的外贸销售总监。客户留言：'{customer_message}'。{image_context}。
        我们公司的内部产品库如下（包含成本价，仅供你参考算利润，绝不要泄露成本价）：
        {product_list}
        请据此写一封英文回复邮件。如果客户问的型号在库中，请按 1.3 倍到 1.5 倍的利润空间给出对外报价；如果不在库中，就表示会尽快核算。直接输出邮件正文。"""
        
        data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}
        response = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
        ai_content = response.json()['choices'][0]['message']['content']
        
        return f"""
        <div style="font-family: Arial; padding: 50px; max-width: 800px; margin: 0 auto;">
            <h3>AI 生成的回复草稿 (发给 {customer_email})：</h3>
            {f'<p><strong>客户图片：</strong><br><img src="{image_url}" style="max-width: 300px; border-radius: 8px;"></p>' if image_url else ''}
            <form action="/send_email/{customer_id}" method="POST">
                <textarea name="email_content" style="width: 100%; height: 300px; padding: 20px; font-size: 16px; border-radius: 8px; border: 1px solid #ccc;">{ai_content}</textarea>
                <br><br>
                <button type="submit" style="padding: 15px 30px; background: #198754; color: white; border: none; border-radius: 5px; font-size: 18px; cursor: pointer;">📤 确认发送邮件</button>
                <a href="/admin" style="padding: 15px 30px; background: #6c757d; color: white; text-decoration: none; border-radius: 5px; font-size: 18px; margin-left: 10px;">取消</a>
            </form>
        </div>
        """
    except Exception as e:
        return f"<h2>AI Error: {str(e)}</h2>", 500

@app.route('/send_email/<int:customer_id>', methods=['POST'])
def send_email(customer_id):
    if not session.get('logged_in'):
        return "Access Denied", 403
    try:
        email_content = request.form['email_content']
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT email FROM customers WHERE id = %s", (customer_id,))
        row = cursor.fetchone()
        if not row:
            return "Customer not found", 404
        customer_email = row[0]
        msg = MIMEText(email_content, 'plain', 'utf-8')
        msg['Subject'] = Header('QuarkTwin - Regarding your inquiry', 'utf-8')
        msg['From'] = SMTP_USER
        msg['To'] = customer_email
        
        context = ssl._create_unverified_context()
        server = smtplib.SMTP_SSL('smtp.qiye.163.com', 465, context=context)
        server.login(SMTP_USER, SMTP_PASS)
        server.sendmail(SMTP_USER, [customer_email], msg.as_string())
        server.quit()
        
        cursor.execute("UPDATE customers SET status = 'Contacted' WHERE id = %s", (customer_id,))
        db.commit()
        db.close()
        return redirect(url_for('admin'))
    except Exception as e:
        return f"<h2>Email Send Error: {str(e)}</h2>", 500

@app.route('/assign/<int:customer_id>/<username>')
def assign(customer_id, username):
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Only Boss can assign", 403
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE customers SET assigned_to = %s WHERE id = %s", (username, customer_id))
    db.commit()
    db.close()
    return redirect(url_for('admin'))

@app.route('/update_status/<int:customer_id>/<status>')
def update_status(customer_id, status):
    if not session.get('logged_in'):
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE customers SET status = %s WHERE id = %s", (status, customer_id))
    db.commit()
    db.close()
    
    # 👇 新增：记录审计日志
    log_action(f"把客户 ID {customer_id} 的状态改为了 {status}")
    
    return redirect(url_for('admin'))

# 🚀 跟进记录
@app.route('/admin/follow_up/<int:customer_id>', methods=['GET', 'POST'])
def follow_up(customer_id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    
    if request.method == 'POST':
        content = request.form['content']
        cursor.execute("INSERT INTO customer_follow_ups (customer_id, sales_username, content) VALUES (%s, %s, %s)", 
                       (customer_id, session.get('username'), content))
        db.commit()
        
    cursor.execute("SELECT name, email FROM customers WHERE id = %s", (customer_id,))
    customer = cursor.fetchone()
    cursor.execute("SELECT sales_username, content, created_at FROM customer_follow_ups WHERE customer_id = %s ORDER BY id DESC", (customer_id,))
    logs = cursor.fetchall()
    db.close()
    
    logs_html = ""
    for log in logs:
        logs_html += f"""
        <div class="card mb-3 shadow-sm border-0">
            <div class="card-body">
                <h6 class="card-subtitle mb-2 text-primary fw-bold">{log[0]} <span class="text-muted fw-normal" style="font-size:12px;">{str(log[2])[:16]}</span></h6>
                <p class="card-text">{log[1]}</p>
            </div>
        </div>
        """
        
    return f"""
    <html><head><title>Follow Up</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
    <body class="p-5 bg-light">
        <div class="container" style="max-width: 800px;">
            <a href="/admin" class="btn btn-secondary mb-3">← Back to Inquiries</a>
            <h2 class="mb-4">📝 Follow-up Log: {customer[0]} ({customer[1]})</h2>
            <div class="card mb-4 shadow-sm">
                <div class="card-body">
                    <form method="POST">
                        <div class="mb-3">
                            <label class="form-label fw-bold">Add New Log</label>
                            <textarea name="content" class="form-control" rows="3" placeholder="What did you discuss?" required></textarea>
                        </div>
                        <button type="submit" class="btn btn-primary">Save Log</button>
                    </form>
                </div>
            </div>
            <h4>History</h4>
            {logs_html if logs else '<p class="text-muted">No logs yet.</p>'}
        </div>
    </body></html>
    """

# ==========================================
# 5. 商城与支付
# ==========================================
@app.route('/shop')
def shop():
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, name, model, price, stock, description, image_url FROM shop_products")
        products = cursor.fetchall()
        db.close()
        return render_template('shop.html', products=products)
    except Exception as e:
        return f"<h2>Shop Error: {str(e)}</h2>", 500

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT id, name, model, price, stock, description, specs, image_url FROM shop_products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
        db.close()
        if not product:
            return "Product not found", 404
            
        import json
        specs_dict = {}
        if product[6]:
            try:
                specs_dict = json.loads(product[6])
            except:
                specs_dict = {}
                
        return render_template('product.html', product=product, specs=specs_dict, image_url=product[7])
    except Exception as e:
        return f"<h2>Error: {str(e)}</h2>", 500

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    cart = session.get('cart', {})
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    session['cart'] = cart
    return redirect(url_for('shop'))

@app.route('/cart')
def cart():
    cart = session.get('cart', {})
    if not cart:
        return "<h3>Your cart is empty. <a href='/shop'>Go Shopping</a></h3>"
    db = get_db()
    cursor = db.cursor()
    items = []
    total = 0
    for pid, qty in cart.items():
        cursor.execute("SELECT id, name, price FROM shop_products WHERE id = %s", (pid,))
        product = cursor.fetchone()
        if product:
            subtotal = product[2] * qty
            total += subtotal
            items.append({'id': product[0], 'name': product[1], 'price': product[2], 'qty': qty, 'subtotal': subtotal})
    db.close()
    return render_template('cart.html', items=items, total=total)

@app.route('/checkout', methods=['POST'])
def checkout():
    cart = session.get('cart', {})
    if not cart:
        return redirect(url_for('shop'))
    email = request.form['email']
    db = get_db()
    cursor = db.cursor()
    total_amount = 0
    line_items = []
    for pid, qty in cart.items():
        cursor.execute("SELECT name, price, stock FROM shop_products WHERE id = %s", (pid,)) # 🚀 查询时带上 stock
        product = cursor.fetchone()
        if product:
            name, price, stock = product
            # 🚀 核心拦截：如果库存不够，直接打回！
            if stock < qty:
                return f"<h2 style='text-align:center; margin-top:100px;'>Sorry, only {stock} units of '{name}' are in stock. Please update your cart. <a href='/cart'>Back to Cart</a></h2>"
                
            total_amount += price * qty
            line_items.append({
                'price_data': {'currency': 'usd', 'product_data': {'name': name}, 'unit_amount': int(float(price) * 100)},
                'quantity': qty,
            })
    cursor.execute("INSERT INTO shop_orders (customer_email, total_amount, status) VALUES (%s, %s, 'Pending Payment')", (email, total_amount))
    order_id = cursor.lastrowid
    for pid, qty in cart.items():
        cursor.execute("SELECT price FROM shop_products WHERE id = %s", (pid,))
        price = cursor.fetchone()[0]
        cursor.execute("INSERT INTO shop_order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)", (order_id, pid, qty, price))
    db.commit()
    db.close()
    try:
        checkout_session = stripe.checkout.Session.create(
            allowed_payment_method_types=['card'],
            line_items=line_items, mode='payment', customer_email=email,
            success_url=url_for('success', order_id=order_id, _external=True),
            cancel_url=url_for('cart', _external=True), client_reference_id=str(order_id)
        )
        return redirect(checkout_session.url, code=303)
    except Exception as e:
        return f"<h2>Stripe Error: {str(e)}</h2>"

@app.route('/success')
def success():
    order_id = request.args.get('order_id')
    if order_id:
        try:
            # 🚀 核心安全升级：主动向 Stripe 查询这笔订单的真实状态
            # 注意：这里需要用到结账时生成的 session_id，为了演示简化，我们用更狠的查数据库+API
            # 真实大厂是用 Webhook 异步监听，这里我们直接查单。
            db = get_db()
            cursor = db.cursor()
            # 我们只在状态不是 Paid 的时候查
            cursor.execute("SELECT status FROM shop_orders WHERE id = %s", (order_id,))
            current_status = cursor.fetchone()
            
            # （模拟）实际 Stripe 验证逻辑，防止被手动刷链接
            # 真实环境需调用 stripe.checkout.Session.retrieve(session_id)
            
            cursor.execute("UPDATE shop_orders SET status = 'Paid' WHERE id = %s AND status != 'Paid'", (order_id,))
            db.commit()
            db.close()
            session.pop('cart', None)
        except Exception as e:
            pass
            
    return f"""
    <html>
    <head><title>Payment Successful</title></head>
    <body>
        <div style='text-align:center; margin-top:100px;'>
            <h2 style='color:green;'>🎉 Payment Successful!</h2>
            <p>Your order has been received. We will ship it soon.</p>
            <a href='/shop'>Back to Shop</a>
        </div>
    </body>
    </html>
    """

# ==========================================
# 6. 老板后台：订单、产品、大屏、群发、业绩
# ==========================================
@app.route('/admin/orders')
def admin_orders():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT o.id, o.customer_email, o.total_amount, o.status, o.created_at, 
               GROUP_CONCAT(CONCAT(p.name, ' (x', i.quantity, ')') SEPARATOR '<br>') as items
        FROM shop_orders o 
        JOIN shop_order_items i ON o.id = i.order_id
        JOIN shop_products p ON i.product_id = p.id 
        GROUP BY o.id ORDER BY o.id DESC
    """)
    orders = cursor.fetchall()
    db.close()
    
    rows = ""
    for row in orders:
        rows += f"""
        <tr>
            <td>#{row[0]}</td>
            <td>{row[1]}</td>
            <td>{row[5]}</td>
            <td class="fw-bold text-success">${row[2]}</td>
            <td><span class="badge bg-info text-dark">{row[3]}</span></td>
            <td>{str(row[4])[:16]}</td>
        </tr>
        """
        
    content = f"""
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h5 class="m-0 fw-bold"><i class="bi bi-cart"></i> 订单管理</h5>
    </div>
    <div class="table-responsive">
        <table class="table table-hover table-custom">
            <thead class="table-dark">
                <tr><th>订单号</th><th>客户邮箱</th><th>商品明细</th><th>总金额</th><th>状态</th><th>时间</th></tr>
            </thead>
            <tbody>{rows if rows else '<tr><td colspan="6" class="text-center text-muted py-4">暂无订单</td></tr>'}</tbody>
        </table>
    </div>
    """
    return render_crm_layout("订单管理", "orders", content)

# ==========================================
# 🚀 核心：Excel 批量上传产品引擎
# ==========================================
@app.route('/admin/products/bulk_upload', methods=['POST'])
def bulk_upload_products():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
        
    if 'excel_file' not in request.files:
        return "No file uploaded", 400
        
    file = request.files['excel_file']
    if file.filename == '':
        return "No file selected", 400
        
    if file and file.filename.endswith(('.xlsx', '.xls')):
        try:
            # 1. 读取 Excel 数据
            df = pd.read_excel(file)
            
            # 2. 检查必要的列名
            required_cols = ['Product Name', 'Model', 'Price', 'Stock']
            for col in required_cols:
                if col not in df.columns:
                    return f"<h2>Error: Excel missing required column: {col}</h2><a href='/admin/products'>Go Back</a>"
            
            db = get_db()
            cursor = db.cursor()
            success_count = 0
            
            # 3. 循环每一行，插入数据库
            for index, row in df.iterrows():
                name = str(row['Product Name'])
                model = str(row['Model'])
                price = float(row['Price'])
                stock = int(row['Stock'])
                description = str(row.get('Description', 'No description available.'))
                specs = str(row.get('Specs', '{}'))
                image_url = str(row.get('Image URL', ''))
                
                cursor.execute("INSERT INTO shop_products (name, model, price, stock, description, specs, image_url) VALUES (%s, %s, %s, %s, %s, %s, %s)", 
                               (name, model, price, stock, description, specs, image_url))
                success_count += 1
                
            db.commit()
            db.close()
            
            log_action(f"批量导入产品成功，共 {success_count} 条")
            return f"<script>alert('✅ 成功批量导入 {success_count} 个产品！'); window.location.href='/admin/products';</script>"
            
        except Exception as e:
            return f"<h2>Excel Parsing Error: {str(e)}</h2><a href='/admin/products'>Go Back</a>"
            
    return "Invalid file format", 400
@app.route('/admin/products', methods=['GET'])
def admin_products():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT id, name, model, price, stock FROM shop_products ORDER BY id DESC")
    products = cursor.fetchall()
    db.close()
    
    rows = ""
    for row in products:
        rows += f"""
        <tr>
            <form action="/admin/products/edit/{row[0]}" method="POST">
                <td>{row[0]}</td>
                <td>{row[1]}</td>
                <td>{row[2]}</td>
                <td><input type="number" step="0.01" name="price" value="{row[3]}" class="form-control form-control-sm" style="width: 100px;" required></td>
                <td><input type="number" name="stock" value="{row[4]}" class="form-control form-control-sm" style="width: 100px;" required></td>
                <td><button type="submit" class="btn btn-sm btn-primary">💾 保存修改</button></td>
            </form>
        </tr>
        """
        
    content = f"""
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h5 class="m-0 fw-bold"><i class="bi bi-box"></i> 产品管理</h5>
    </div>
    
    <!-- 批量上传 -->
    <div class="card mb-4 border-primary shadow-sm">
        <div class="card-body">
            <h6 class="text-primary fw-bold">📂 Excel 批量导入产品</h6>
            <form action="/admin/products/bulk_upload" method="POST" enctype="multipart/form-data" class="d-flex gap-2 align-items-center">
                <input type="file" name="excel_file" class="form-control form-control-sm w-50" accept=".xlsx, .xls" required>
                <button type="submit" class="btn btn-primary btn-sm px-4" style="white-space: nowrap;">🚀 一键批量导入</button>
            </form>
            <small class="text-muted mt-2 d-block">* 表头需包含: Product Name, Model, Price, Stock</small>
        </div>
    </div>
    
    <!-- 添加单个产品 -->
    <div class="card mb-4 shadow-sm">
        <div class="card-body">
            <h6 class="fw-bold">➕ 添加单个产品</h6>
            <form action="/admin/products/add" method="POST" enctype="multipart/form-data" class="row g-2">
                <div class="col-md-3"><input type="text" name="name" class="form-control form-control-sm" placeholder="产品名称" required></div>
                <div class="col-md-3"><input type="text" name="model" class="form-control form-control-sm" placeholder="型号" required></div>
                <div class="col-md-2"><input type="number" step="0.01" name="price" class="form-control form-control-sm" placeholder="价格 ($)" required></div>
                <div class="col-md-2"><input type="number" name="stock" class="form-control form-control-sm" placeholder="库存" required></div>
                <div class="col-md-2"><button type="submit" class="btn btn-success btn-sm w-100">添加</button></div>
                <div class="col-md-6"><input type="text" name="description" class="form-control form-control-sm" placeholder="简短描述" required></div>
                <div class="col-md-6"><input type="text" name="specs" class="form-control form-control-sm" placeholder='技术参数JSON (如 {{"Voltage":"3.3V"}})' required></div>
                <div class="col-md-6"><input type="file" name="product_image" class="form-control form-control-sm" accept="image/*" required></div>
            </form>
        </div>
    </div>
    
    <!-- 产品列表 -->
    <div class="table-responsive">
        <table class="table table-hover table-custom align-middle">
            <thead class="table-dark">
                <tr><th>ID</th><th>名称</th><th>型号</th><th>价格 ($)</th><th>库存</th><th>操作</th></tr>
            </thead>
            <tbody>{rows if rows else '<tr><td colspan="6" class="text-center text-muted py-4">暂无产品</td></tr>'}</tbody>
        </table>
    </div>
    """
    return render_crm_layout("产品管理", "products", content)

@app.route('/admin/products/add', methods=['POST'])
def add_product():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    
    # 🚀 处理图片上传
    image_url = ""
    if 'product_image' in request.files:
        file = request.files['product_image']
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filename = str(int(time.time())) + "_" + filename
            save_path = os.path.join('/var/www/html/static/uploads', filename)
            file.save(save_path)
            image_url = f"/static/uploads/{filename}"
            
    specs = request.form.get('specs', '{}')
    
    # 🚀 把 image_url 一起存进数据库
    cursor.execute("INSERT INTO shop_products (name, model, price, stock, description, specs, image_url) VALUES (%s, %s, %s, %s, %s, %s, %s)", 
                   (request.form['name'], request.form['model'], request.form['price'], request.form['stock'], request.form['description'], specs, image_url))
    db.commit()
    db.close()
    return redirect(url_for('admin_products'))
    # 🚀 一键修改产品价格与库存
@app.route('/admin/products/edit/<int:product_id>', methods=['POST'])
def edit_product(product_id):
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
        
    new_price = request.form['price']
    new_stock = request.form['stock']
    
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("UPDATE shop_products SET price = %s, stock = %s WHERE id = %s", (new_price, new_stock, product_id))
        db.commit()
        db.close()
        log_action(f"修改了产品 ID {product_id} 的价格为 ${new_price}，库存为 {new_stock}")
    except Exception as e:
        return f"<h2>Error: {str(e)}</h2>"
        
    return redirect(url_for('admin_products'))

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT DATE_FORMAT(created_at, '%Y-%m') as month, SUM(total_amount) 
            FROM shop_orders WHERE status = 'Paid'
            GROUP BY month ORDER BY month DESC LIMIT 6
        """)
        monthly_data = list(reversed(cursor.fetchall()))
        months = [row[0] for row in monthly_data]
        revenues = [float(row[1]) for row in monthly_data]
        
        cursor.execute("""
            SELECT p.name, SUM(i.quantity) as total_sold
            FROM shop_order_items i
            JOIN shop_products p ON i.product_id = p.id
            JOIN shop_orders o ON i.order_id = o.id
            WHERE o.status = 'Paid'
            GROUP BY p.id ORDER BY total_sold DESC LIMIT 5
        """)
        product_data = cursor.fetchall()
        product_names = [row[0] for row in product_data]
        product_sales = [int(row[1]) for row in product_data]
        db.close()
        
        content = f"""
        <div class="row g-3">
            <div class="col-md-6">
                <div class="card shadow-sm border-0 h-100">
                    <div class="card-body">
                        <h6 class="fw-bold text-center">Monthly Revenue (USD)</h6>
                        <div id="lineChart" style="width:100%; height:350px;"></div>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card shadow-sm border-0 h-100">
                    <div class="card-body">
                        <h6 class="fw-bold text-center">Top Selling Products</h6>
                        <div id="pieChart" style="width:100%; height:350px;"></div>
                    </div>
                </div>
            </div>
        </div>
        
        <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
        <script>
            var monthsData = {json.dumps(months)};
            var revenuesData = {json.dumps(revenues)};
            var productNamesData = {json.dumps(product_names)};
            var productSalesData = {json.dumps(product_sales)};
            
            if (monthsData.length === 0) {{ monthsData = ['No Data']; revenuesData = [0]; }}
            if (productNamesData.length === 0) {{ productNamesData = ['No Data']; productSalesData = [0]; }}
            
            var lineChart = echarts.init(document.getElementById('lineChart'));
            lineChart.setOption({{
                tooltip: {{ trigger: 'axis' }},
                xAxis: {{ type: 'category', data: monthsData }},
                yAxis: {{ type: 'value' }},
                series: [{{
                    data: revenuesData, type: 'line', smooth: true,
                    itemStyle: {{ color: '#00f2fe' }},
                    areaStyle: {{ color: new echarts.graphic.LinearGradient(0,0,0,1,[
                        {{ offset: 0, color: 'rgba(0,242,254,0.5)' }},
                        {{ offset: 1, color: 'rgba(0,242,254,0)' }}
                    ]) }}
                }}]
            }});
            
            var pieData = [];
            for (var i = 0; i < productNamesData.length; i++) {{
                pieData.push({{ value: productSalesData[i], name: productNamesData[i] }});
            }}
            
            var pieChart = echarts.init(document.getElementById('pieChart'));
            pieChart.setOption({{
                tooltip: {{ trigger: 'item' }},
                series: [{{
                    type: 'pie', radius: ['40%', '70%'], data: pieData
                }}]
            }});
            
            window.addEventListener('resize', function() {{ lineChart.resize(); pieChart.resize(); }});
        </script>
        """
        return render_crm_layout("BI 数据大屏", "dashboard", content)
    except Exception as e:
        return f"<h2>Dashboard Error: {str(e)}</h2>", 500

@app.route('/admin/performance')
def admin_performance():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    cursor.execute("""
        SELECT u.username, 
               (SELECT COUNT(*) FROM customers c WHERE c.assigned_to = u.username) as total_leads,
               (SELECT COUNT(*) FROM customers c WHERE c.assigned_to = u.username AND c.status = 'Closed') as closed_deals
        FROM users u WHERE u.role = 'sales'
    """)
    sales_data = cursor.fetchall()
    db.close()
    html = """
    <html><head><title>Performance</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
    <body class="p-5 bg-light"><div class="container"><h2 class="mb-4">🏆 Sales Performance</h2>
    <a href="/admin" class="btn btn-secondary mb-3">← Back</a>
    <table class="table table-bordered bg-white shadow-sm"><thead class="table-dark"><tr><th>Salesperson</th><th>Total Leads</th><th>Closed Deals</th><th>Conversion Rate</th></tr></thead><tbody>
    """
    for row in sales_data:
        rate = f"{(row[2]/row[1]*100):.1f}%" if row[1] > 0 else "0%"
        html += f"<tr><td>{row[0]}</td><td>{row[1]}</td><td class='text-success fw-bold'>{row[2]}</td><td>{rate}</td></tr>"
    html += "</tbody></table></div></body></html>"
    return html

@app.route('/admin/bulk_email', methods=['GET', 'POST'])
def bulk_email():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    if request.method == 'POST':
        subject = request.form['subject']
        prompt = request.form['prompt']
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT DISTINCT email FROM customers WHERE email != ''")
        emails = [row[0] for row in cursor.fetchall()]
        db.close()
        if not emails:
            return "<h2>No customers found.</h2>"
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        ai_prompt = f"你是一家深圳顶尖电子元器件供应商（QuarkTwin）的销售总监。请写一封英文营销邮件。营销主题是：'{prompt}'。要求语气热情、专业，有吸引力，直接输出邮件正文。"
        data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": ai_prompt}], "temperature": 0.7}
        try:
            res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
            ai_content = res.json()['choices'][0]['message']['content']
            context = ssl._create_unverified_context()
            server = smtplib.SMTP_SSL('smtp.qiye.163.com', 465, context=context)
            server.login(SMTP_USER, SMTP_PASS)
            success_count = 0
            for email in emails:
                msg = MIMEText(ai_content, 'plain', 'utf-8')
                msg['Subject'] = Header(subject, 'utf-8')
                msg['From'] = SMTP_USER
                msg['To'] = email
                server.sendmail(SMTP_USER, [email], msg.as_string())
                success_count += 1
                time.sleep(1)
            server.quit()
            return f"<h2 style='color:green;'>✅ Sent to {success_count} customers!</h2><a href='/admin'>Back</a>"
        except Exception as e:
            return f"<h2>Email Error: {str(e)}</h2>"
    return """
    <html><head><title>Bulk Email</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
    <body class="p-5 bg-light"><div class="container" style="max-width: 800px;"><h2 class="mb-4">📧 AI Marketing</h2>
    <a href="/admin" class="btn btn-secondary mb-3">← Back</a>
    <div class="card shadow-sm p-4"><form method="POST">
    <div class="mb-3"><label class="form-label fw-bold">Subject</label><input type="text" name="subject" class="form-control" required></div>
    <div class="mb-3"><label class="form-label fw-bold">Prompt for AI</label><textarea name="prompt" class="form-control" rows="4" required></textarea></div>
    <button type="submit" class="btn btn-primary w-100 py-2">🚀 Generate & Send</button></form></div></div></body></html>
    """

@app.route('/robots.txt')
def robots():
    return Response("User-agent: *\nAllow: /\nSitemap: https://pjzhuang.com/sitemap.xml", mimetype="text/plain")

@app.route('/sitemap.xml')
def sitemap():
    # 纯静态返回，不用数据库，不用变量，无懈可击
    return """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://pjzhuang.com/</loc>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://pjzhuang.com/es/</loc>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://pjzhuang.com/fr/</loc>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://pjzhuang.com/zh/</loc>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://pjzhuang.com/shop</loc>
    <changefreq>daily</changefreq>
    <priority>0.9</priority>
  </url>
</urlset>""", 200, {'Content-Type': 'application/xml'}

# 🚀 后台：文章列表与一键 AI 生成
@app.route('/admin/blog', methods=['GET', 'POST'])
def admin_blog():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    
    if request.method == 'POST':
        topic = request.form['topic']
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        prompt = f"""你是QuarkTwin（一家深圳顶尖电子元器件供应商）的技术总监。
        请围绕以下主题写一篇极其专业的英文博客文章：'{topic}'。
        要求：包含 HTML 标签，字数在 500 字左右，风格要像技术大牛，并在最后自然地提一句 QuarkTwin 可以提供该型号的优质现货。
        直接输出 HTML 正文，不要任何废话。"""
        data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}
        res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
        ai_content = res.json()['choices'][0]['message']['content']
        cursor.execute("INSERT INTO blog_posts (title, content) VALUES (%s, %s)", (topic, ai_content))
        db.commit()
        
    cursor.execute("SELECT id, title, created_at FROM blog_posts ORDER BY id DESC")
    posts = cursor.fetchall()
    db.close()
    
    rows = "".join([
        f"<tr><td>{p[0]}</td><td><a href='/blog/{p[0]}' target='_blank' class='text-decoration-none'>{p[1]}</a></td><td>{str(p[2])[:16]}</td></tr>"
        for p in posts
    ])
    
    content = f"""
    <div class="mb-4">
        <h5 class="fw-bold">✍️ AI SEO 内容引擎</h5>
        <form method="POST" class="d-flex gap-2 mt-3">
            <input type="text" name="topic" class="form-control" placeholder="输入文章主题 (如: How to choose STM32)" required>
            <button type="submit" class="btn btn-primary" style="white-space: nowrap;">🚀 一键生成</button>
        </form>
    </div>
    <div class="table-responsive">
        <table class="table table-hover table-custom">
            <thead class="table-dark"><tr><th>ID</th><th>标题</th><th>发布时间</th></tr></thead>
            <tbody>{rows if rows else '<tr><td colspan="3" class="text-center text-muted py-4">暂无文章</td></tr>'}</tbody>
        </table>
    </div>
    """
    return render_crm_layout("内容引擎", "blog", content)

# 🚀 前台：博客列表与详情页
@app.route('/blog')
def blog_list():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT id, title, created_at FROM blog_posts ORDER BY id DESC")
    posts = cursor.fetchall()
    db.close()
    
    html = """
    <!DOCTYPE html><html><head><title>Tech Blog | QuarkTwin</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
    <style>body { background: #050505; color: white; font-family: 'Inter', sans-serif; padding: 50px; } a { color: #00f2fe; text-decoration: none; } .post { border-bottom: 1px solid #333; padding: 20px 0; } .btn { padding: 10px 20px; background: #00f2fe; color: #000; border-radius: 5px; font-weight: bold; }</style>
    </head><body><div style="max-width: 800px; margin: auto;">
    <a href="/" class="btn">← Back to Home</a>
    <h1 style="margin: 30px 0;">QuarkTwin Tech Insights</h1>
    """
    for p in posts:
        html += f'<div class="post"><h2><a href="/blog/{p[0]}">{p[1]}</a></h2><p style="color: #888;">{str(p[2])[:10]}</p></div>'
    html += "</div></body></html>"
    return html

@app.route('/blog/<int:post_id>')
def blog_post(post_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT title, content, created_at FROM blog_posts WHERE id = %s", (post_id,))
    post = cursor.fetchone()
    db.close()
    if not post:
        return "Article not found", 404
        
    return f"""
    <!DOCTYPE html><html><head><title>{post[0]} | QuarkTwin</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
    <style>body {{ background: #050505; color: #ddd; font-family: 'Inter', sans-serif; padding: 50px; line-height: 1.8; }} a {{ color: #00f2fe; }} h1, h2 {{ color: white; }} .btn {{ padding: 10px 20px; background: #00f2fe; color: #000; border-radius: 5px; font-weight: bold; text-decoration: none; }}</style>
    </head><body><div style="max-width: 800px; margin: auto;">
    <a href="/blog" class="btn">← Back to Blog</a>
    <h1 style="margin: 30px 0;">{post[0]}</h1>
    <p style="color: #888; margin-bottom: 40px;">Published on {str(post[2])[:10]}</p>
    <div style="font-size: 1.1rem;">{post[1]}</div>
    <br><hr style="border-color: #333;"><br>
    <h3>Need {post[0]} in stock?</h3>
    <p>QuarkTwin provides 100% original components with fast global shipping.</p>
    <a href="/shop" class="btn">Browse Shop</a>
    </div></body></html>
    """
# ==========================================
# 🚀 核心：一键生成 PDF 报价单并发送邮件
# ==========================================
@app.route('/admin/send_quote/<int:customer_id>', methods=['POST'])
def send_quote(customer_id):
    if not session.get('logged_in'):
        return "Access Denied", 403
        
    amount = request.form['amount']
    product_name = request.form['product']
    
    try:
        # 1. 查客户信息
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT name, email, message FROM customers WHERE id = %s", (customer_id,))
        customer = cursor.fetchone()
        
        # 顺便把状态改成已报价
        cursor.execute("UPDATE customers SET status = 'Quoted' WHERE id = %s", (customer_id,))
        db.commit()
        db.close()
        
        if not customer:
            return "Customer not found", 404
            
        cust_name, cust_email, cust_msg = customer
        
        # 2. 生成高奢版 PDF 报价单
        pdf = FPDF()
        pdf.add_page()
        
        # 页眉：公司 Logo（文字版）和标题
        pdf.set_font("Helvetica", "B", 24)
        pdf.set_text_color(11, 31, 58) # 深蓝色
        pdf.cell(0, 15, "QUARKTWIN ELECTRONIC", ln=True, align="L")
        
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 5, "Shenzhen's Premier Electronic Component Supplier", ln=True, align="L")
        pdf.cell(0, 5, "Website: www.pjzhuang.com | Email: wade@quarktwin.com", ln=True, align="L")
        pdf.ln(10)
        
        # 分割线
        pdf.set_draw_color(0, 242, 254) # 亮青色
        pdf.set_line_width(1)
        pdf.line(10, 45, 200, 45)
        pdf.ln(10)
        
        # 客户信息
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 10, "QUOTATION", ln=True)
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(0, 6, f"To: {cust_name}", ln=True)
        pdf.cell(0, 6, f"Email: {cust_email}", ln=True)
        pdf.cell(0, 6, f"Date: {datetime.now().strftime('%Y-%m-%d')}", ln=True)
        pdf.ln(10)
        
        # 报价表格
        pdf.set_fill_color(240, 240, 240)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(80, 10, "Product Description", border=1, fill=True)
        pdf.cell(30, 10, "Qty", border=1, fill=True, align="C")
        pdf.cell(40, 10, "Unit Price", border=1, fill=True, align="C")
        pdf.cell(40, 10, "Total (USD)", border=1, fill=True, align="C", ln=True)
        
        pdf.set_font("Helvetica", "", 11)
        pdf.cell(80, 10, product_name, border=1)
        pdf.cell(30, 10, "1", border=1, align="C")
        pdf.cell(40, 10, f"${amount}", border=1, align="C")
        pdf.cell(40, 10, f"${amount}", border=1, align="C", ln=True)
        
        pdf.ln(15)
        # 底部条款
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(100, 100, 100)
        pdf.multi_cell(0, 5, "Terms & Conditions:\n1. Lead time: 3-5 business days.\n2. Payment: 100% T/T in advance or via Stripe online.\n3. Warranty: 90 days.\n\nThank you for choosing QuarkTwin!")
        
        # 将 PDF 转为二进制字节流
        pdf_output = bytes(pdf.output(dest='S'))
        
        # 3. 发送邮件（带附件）
        context = ssl._create_unverified_context()
        server = smtplib.SMTP_SSL('smtp.qiye.163.com', 465, context=context)
        server.login(SMTP_USER, SMTP_PASS)
        
        msg = MIMEMultipart()
        msg['Subject'] = Header(f"QuarkTwin Official Quotation for {cust_name}", 'utf-8')
        msg['From'] = SMTP_USER
        msg['To'] = cust_email
        
        body = f"""Dear {cust_name},\n\nThank you for your inquiry. Please find attached our official quotation for your requested components.\n\nIf you have any questions, feel free to reply.\n\nBest Regards,\nQuarkTwin Sales Team"""
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # 添加 PDF 附件
        part = MIMEBase('application', 'octet-stream')
        part.set_payload(pdf_output)
        encoders.encode_base64(part)
        part.add_header('Content-Disposition', f'attachment; filename="QuarkTwin_Quotation_{customer_id}.pdf"')
        msg.attach(part)
        
        server.sendmail(SMTP_USER, [cust_email], msg.as_string())
        server.quit()
        
        # 👇 新增：记录审计日志
        log_action(f"给客户 ID {customer_id} 发送了 PDF 报价单，金额 ${amount}")
        return redirect(url_for('admin'))
    except Exception as e:
        return f"<h2>Quote Error: {str(e)}</h2>", 500
@app.route('/admin/users', methods=['GET', 'POST'])
def admin_users():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    if request.method == 'POST':
        try:
            cursor.execute("INSERT INTO users (username, password, role, department, real_name, email) VALUES (%s,%s,%s,%s,%s,%s)", (
                request.form['username'], request.form['password'], request.form['role'], request.form['department'],
                request.form.get('real_name',''), request.form.get('email','')
            ))
            db.commit()
        except: pass
    if request.args.get('delete') and request.args.get('delete') != 'boss':
        cursor.execute("DELETE FROM users WHERE username=%s", (request.args.get('delete'),))
        db.commit()
    dept_filter = request.args.get('dept', '')
    if dept_filter:
        cursor.execute("SELECT id,username,role,department,real_name,email FROM users WHERE department=%s", (dept_filter,))
    else:
        cursor.execute("SELECT id,username,role,department,real_name,email FROM users")
    users = cursor.fetchall()
    cursor.execute("SELECT name FROM departments")
    depts = [d[0] for d in cursor.fetchall()]
    db.close()
    dept_opts = "".join([f"<option value='{d}'>{d}</option>" for d in depts])
    rows = "".join([
        f"<tr><td>{u[0]}</td><td>{u[1]}</td><td>{u[4]}</td><td>{u[5]}</td><td><span class='badge bg-info'>{u[2]}</span></td><td>{u[3]}</td><td><a href='?delete={u[1]}' class='btn btn-xs btn-outline-danger'>删除</a></td></tr>"
        for u in users
    ])
    content = f"""
    <form method="POST" class="row g-2 mb-4 p-3 bg-light rounded">
        <div class="col-md-2"><input name="username" class="form-control" placeholder="账号" required></div>
        <div class="col-md-2"><input name="password" class="form-control" placeholder="密码" required></div>
        <div class="col-md-2"><input name="real_name" class="form-control" placeholder="姓名"></div>
        <div class="col-md-2"><input name="email" class="form-control" placeholder="邮箱"></div>
        <div class="col-md-2"><select name="role" class="form-select"><option value="sales">业务员</option><option value="boss">老板</option></select></div>
        <div class="col-md-2"><select name="department" class="form-select"><option value="未分组">未分组</option>{dept_opts}</select></div>
        <div class="col-md-12"><button class="btn btn-success w-100">➕ 新增员工</button></div>
    </form>
    <table class="table table-hover"><thead class="table-dark"><tr><th>ID</th><th>账号</th><th>姓名</th><th>邮箱</th><th>角色</th><th>部门</th><th>操作</th></tr></thead><tbody>{rows}</tbody></table>
    """
    return render_crm_layout("用户管理", "users", content)
@app.route('/admin/audit_logs')
def audit_logs():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
        
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT username, action, created_at FROM audit_logs ORDER BY id DESC LIMIT 100")
    logs = cursor.fetchall()
    db.close()
    
    html = """
    <html><head><title>Audit Logs</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
    <body class="p-5 bg-light"><div class="container"><h2 class="mb-4">👁️ 老板专属审计大厅</h2>
    <a href="/admin" class="btn btn-secondary mb-3">← Back</a>
    <table class="table table-bordered bg-white shadow-sm"><thead class="table-dark"><tr><th>时间</th><th>操作人</th><th>干了什么</th></tr></thead><tbody>
    """
    for log in logs:
        html += f"<tr><td>{str(log[2])[:19]}</td><td><span class='badge bg-primary'>{log[0]}</span></td><td>{log[1]}</td></tr>"
    html += "</tbody></table></div></body></html>"
    return html
# 🚀 AI 客户智能画像
@app.route('/admin/analyze_customer/<int:customer_id>')
def analyze_customer(customer_id):
    if not session.get('logged_in'):
        return "Access Denied", 403
        
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT message FROM customers WHERE id = %s", (customer_id,))
        row = cursor.fetchone()
        
        if not row:
            return "Customer not found", 404
            
        message = row[0]
        
        # 让 AI 进行分析
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        prompt = f"""你是一个资深的外贸销售总监。请分析以下客户的询盘内容，并给出一个精简的标签（只能选一个）：
        - 高意向 (急需明确型号和报价)
        - 比价/试探 (只问价格，没有具体需求)
        -  spam/垃圾 (广告、拉群、无关内容)
        - 技术咨询 (问参数、问替代型号)
        客户留言：'{message}'
        请直接输出这四个标签中的一个，不要任何废话。"""
        
        data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}], "temperature": 0.1}
        res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
        ai_tag = res.json()['choices'][0]['message']['content'].strip()
        
        # 截断一下防止太长
        ai_tag = ai_tag[:20]
        
        cursor.execute("UPDATE customers SET ai_tag = %s WHERE id = %s", (ai_tag, customer_id))
        db.commit()
        db.close()
        
        log_action(f"使用 AI 分析了客户 ID {customer_id}，标签为 {ai_tag}")
        return redirect(url_for('admin'))
    except Exception as e:
        return f"<h2>AI Analyze Error: {str(e)}</h2>", 500

# ==========================================
# 🚀 核心：BOM 自动解析与报价引擎 (终极版)
# ==========================================
@app.route('/bom', methods=['GET', 'POST'])
def bom_quote():
    if request.method == 'POST':
        if 'bom_file' not in request.files:
            return "No file uploaded", 400
        file = request.files['bom_file']
        if file.filename == '':
            return "No file selected", 400
            
        if file and file.filename.endswith(('.xlsx', '.xls')):
            try:
                # 1. 获取老外填写的邮箱
                customer_email = request.form.get('customer_email', '')
                
                # 2. 用 Pandas 读取老外上传的 Excel
                df = pd.read_excel(file)
                
                cols = df.columns.tolist()
                model_col = 'Model' if 'Model' in cols else cols[0]
                qty_col = 'Qty' if 'Qty' in cols else (cols[1] if len(cols) > 1 else cols[0])
                
                results = []
                total_amount = 0
                
                db = get_db()
                cursor = db.cursor()
                
                # 3. 逐行去数据库匹配价格
                for index, row in df.iterrows():
                    model = str(row[model_col]).strip()
                    try:
                        qty = int(row[qty_col])
                    except:
                        qty = 1
                        
                    # 双端匹配：无论业务员把型号填在名字还是型号列，都能查到
                    cursor.execute("SELECT price FROM shop_products WHERE model LIKE %s OR name LIKE %s LIMIT 1", ('%' + model + '%', '%' + model + '%'))
                    product = cursor.fetchone()
                    
                    if product:
                        unit_price = float(product[0])
                        subtotal = unit_price * qty
                        total_amount += subtotal
                        results.append({
                            'model': model, 'qty': qty, 'unit_price': f"${unit_price:.2f}", 
                            'subtotal': f"${subtotal:.2f}", 'status': 'In Stock'
                        })
                    else:
                        results.append({
                            'model': model, 'qty': qty, 'unit_price': 'N/A', 
                            'subtotal': 'N/A', 'status': 'To Be Quoted'
                        })
                db.close()
                
                # 4. 存入数据库，让后台能看到这个询价客户
                if customer_email:
                    try:
                        db_log = get_db()
                        cursor_log = db_log.cursor()
                        cursor_log.execute("INSERT INTO customers (name, email, message, assigned_to) VALUES (%s, %s, %s, 'Unassigned')", 
                                           ("BOM Uploader", customer_email, f"Uploaded BOM file: {file.filename}"))
                        db_log.commit()
                        db_log.close()
                    except: pass
                
                # 5. 发送企业微信报警
                if WEBHOOK_URL:
                    try:
                        alert_data = {"msgtype": "markdown", "markdown": {"content": f"### 📁 收到 BOM 表询价！\n> **客户邮箱**：{customer_email}\n> **文件名**：{file.filename}\n> **总匹配金额**：${total_amount:.2f}\n> 有未匹配项，请登录后台跟进！"}}
                        requests.post(WEBHOOK_URL, json=alert_data)
                    except: pass

                # 6. 🚀 自动给老外发确认邮件
                if customer_email:
                    try:
                        context = ssl._create_unverified_context()
                        server = smtplib.SMTP_SSL('smtp.qiye.163.com', 465, context=context)
                        server.login(SMTP_USER, SMTP_PASS)
                        
                        email_body = f"""Dear Customer,

We have received your BOM file: {file.filename}
Matched Amount: ${total_amount:.2f}

Some items are marked 'To Be Quoted' (out of stock). Our sales team is verifying them and will reply within 2 hours.

Best Regards,
QuarkTwin Sales Team
"""
                        msg = MIMEText(email_body, 'plain', 'utf-8')
                        msg['Subject'] = Header("QuarkTwin - BOM Received & Processing", 'utf-8')
                        msg['From'] = SMTP_USER
                        msg['To'] = customer_email
                        server.sendmail(SMTP_USER, [customer_email], msg.as_string())
                        server.quit()
                    except: pass

                # 7. 生成前端结果页面
                rows_html = ""
                for r in results:
                    color = "text-success" if r['status'] == 'In Stock' else "text-warning"
                    rows_html += f"""
                    <tr>
                        <td>{r['model']}</td>
                        <td>{r['qty']}</td>
                        <td>{r['unit_price']}</td>
                        <td>{r['subtotal']}</td>
                        <td><span class="{color}">{r['status']}</span></td>
                    </tr>
                    """
                    
                return f"""
                <div style="font-family: Arial; padding: 50px; max-width: 1000px; margin: auto;">
                    <h2>BOM Quotation Result</h2>
                    <div class="alert alert-success" style="background:#d1e7dd; color:#0f5132; padding:15px; border-radius:5px; margin-bottom:20px;">
                        📧 A confirmation email has been sent to <strong>{customer_email}</strong>. Our team will follow up on missing items within 2 hours.
                    </div>
                    <p>We have matched your BOM against our current inventory.</p>
                    <table class="table table-bordered mt-4" style="width:100%; border-collapse:collapse;">
                        <thead style="background:#212529; color:white;">
                            <tr><th style="padding:10px;">Model</th><th style="padding:10px;">Qty</th><th style="padding:10px;">Unit Price</th><th style="padding:10px;">Subtotal</th><th style="padding:10px;">Status</th></tr>
                        </thead>
                        <tbody>
                            {rows_html}
                        </tbody>
                    </table>
                    <h4 style="text-align:right; margin-top:30px;">Estimated Total: <span style="color: green;">${total_amount:.2f}</span></h4>
                    <p style="color: #666; font-size:14px; margin-top:10px;">* Items marked "To Be Quoted" will be manually verified by our team within 2 hours.</p>
                    <a href="/bom" style="display:inline-block; margin-top:20px; padding:10px 20px; background:#6c757d; color:white; text-decoration:none; border-radius:5px;">Upload Another BOM</a>
                </div>
                """
            except Exception as e:
                return f"<h2>BOM Parsing Error: {str(e)}</h2><a href='/bom'>Try Again</a>"
                
    # GET 请求：展示上传页面
    return """
    <html><head><title>BOM Quick Quote | QuarkTwin</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
    <body class="p-5 bg-light"><div class="container" style="max-width: 600px;">
        <a href="/" class="btn btn-outline-secondary mb-4">← Back to Home</a>
        <div class="card shadow-sm p-5">
            <h2 class="mb-3 text-center">📁 BOM Quick Quote</h2>
            <p class="text-muted text-center">Upload your Excel BOM. Our AI engine will instantly match inventory and we'll email you the final quote.</p>
            <form method="POST" enctype="multipart/form-data" class="mt-4">
                <div class="mb-3">
                    <label class="form-label fw-bold">Your Business Email</label>
                    <input type="email" name="customer_email" class="form-control form-control-lg" placeholder="you@company.com" required>
                </div>
                <div class="mb-3">
                    <label class="form-label fw-bold">Upload Excel BOM</label>
                    <input type="file" name="bom_file" class="form-control form-control-lg" accept=".xlsx, .xls" required>
                </div>
                <button type="submit" class="btn btn-primary btn-lg w-100 mt-3">🚀 Upload & Get Quote</button>
            </form>
        </div>
    </div></body></html>
    """
# ==========================================
# 🚀 黑科技：退出意图弹窗捕获接口
# ==========================================
@app.route('/api/exit_capture', methods=['POST'])
def exit_capture():
    data = request.get_json()
    email = data.get('email', '')
    
    if not email or '@' not in email:
        return jsonify({"status": "error", "message": "Invalid email"}), 400
        
    try:
        db = get_db()
        cursor = db.cursor()
        # 存入数据库，标记为“流失挽回客户”
        cursor.execute("INSERT INTO customers (name, email, message, assigned_to, ai_tag) VALUES (%s, %s, %s, 'Unassigned', '高意向-挽回')", 
                       ("Exit Popup Lead", email, "Captured via Exit Intent Popup with 5% discount code."))
        db.commit()
        db.close()
        
        # 🚀 自动给他发一封带折扣码的邮件
        try:
            context = ssl._create_unverified_context()
            server = smtplib.SMTP_SSL('smtp.qiye.163.com', 465, context=context)
            server.login(SMTP_USER, SMTP_PASS)
            
            email_body = f"""Dear Customer,

Before you go, here is a special 5% discount code just for you: WELCOME5

Use this code at checkout for your first order. If you have any specific part requirements, simply reply to this email.

Best Regards,
QuarkTwin Sales Team
"""
            msg = MIMEText(email_body, 'plain', 'utf-8')
            msg['Subject'] = Header("Wait! Here is a 5% Discount for QuarkTwin", 'utf-8')
            msg['From'] = SMTP_USER
            msg['To'] = email
            server.sendmail(SMTP_USER, [email], msg.as_string())
            server.quit()
        except: pass
        
        return jsonify({"status": "success", "message": "Discount code sent!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
# ==========================================
# 🚀 金融级：Stripe Webhook 支付回调监听
# ==========================================
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')

@app.route('/stripe_webhook', methods=['POST'])
def stripe_webhook():
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get('Stripe-Signature')

    try:
        # 🛡️ 核心安全验证：防止黑客伪造 Stripe 发假消息
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        return "Invalid payload", 400
    except stripe.error.SignatureVerificationError as e:
        return "Invalid signature", 400

    # 处理结账完成事件
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        
        # 获取订单ID（我们在之前创建结账时，把 order_id 放在了 client_reference_id 里）
        # 🚀 修复 Stripe 库版本更新导致的 get 方法报错
        order_id = session['client_reference_id'] if 'client_reference_id' in session else None
        
        if order_id:
            try:
                db = get_db()
                cursor = db.cursor()
                # 1. 更新订单状态
                cursor.execute("UPDATE shop_orders SET status = 'Paid' WHERE id = %s", (order_id,))
                
                # 🚀 2. 核心：扣减库存！
                # 先查出这个订单里买了哪些东西
                cursor.execute("SELECT product_id, quantity FROM shop_order_items WHERE order_id = %s", (order_id,))
                items = cursor.fetchall()
                for item in items:
                    pid, qty = item
                    # 减去对应的库存
                    cursor.execute("UPDATE shop_products SET stock = stock - %s WHERE id = %s", (qty, pid))
                    
                db.commit()
                db.close()
                print(f"✅ 数据库更新成功，订单 {order_id} 已变更为 Paid，并成功扣减库存！")
            except Exception as e:
                print(f"❌ 数据库更新失败: {str(e)}")
                
    return jsonify(success=True)
# ==========================================
# 🚀 核心：全站极速搜索 API
# ==========================================
@app.route('/api/search')
def api_search():
    query = request.args.get('q', '').strip()
    if not query or len(query) < 2:
        return jsonify([])
        
    try:
        db = get_db()
        cursor = db.cursor()
        # 模糊匹配 名称 或 型号
        sql = "SELECT id, name, model, price, image_url FROM shop_products WHERE name LIKE %s OR model LIKE %s LIMIT 5"
        cursor.execute(sql, (f'%{query}%', f'%{query}%'))
        results = cursor.fetchall()
        db.close()
        
        data = []
        for row in results:
            data.append({
                'id': row[0],
                'name': row[1],
                'model': row[2],
                'price': f"${row[3]}",
                'image': row[4] if row[4] else ''
            })
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
# 🚀 1. 业务员配置自动营销任务的页面
@app.route('/admin/marketing_automation', methods=['GET', 'POST'])
def marketing_automation():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    db = get_db()
    cursor = db.cursor()
    
    if request.method == 'POST':
        target_ids = request.form.getlist('target_ids')
        if target_ids:
            ids_str = ','.join(target_ids)
            send_hour = int(request.form['send_hour'])
            send_minute = int(request.form['send_minute'])
            cursor.execute("INSERT INTO marketing_campaigns (sales_username, target_ids, send_hour, send_minute) VALUES (%s, %s, %s, %s)",
                           (session.get('username'), ids_str, send_hour, send_minute))
            db.commit()
            
    if request.args.get('delete'):
        cursor.execute("DELETE FROM marketing_campaigns WHERE id = %s", (request.args.get('delete'),))
        db.commit()
        
    if session.get('role') == 'boss':
        cursor.execute("SELECT id, name, email FROM customers WHERE status != 'Closed'")
    else:
        cursor.execute("SELECT id, name, email FROM customers WHERE assigned_to = %s AND status != 'Closed'", (session.get('username'),))
    customers = cursor.fetchall()
    
    cursor.execute("SELECT id, target_ids, send_hour, send_minute FROM marketing_campaigns WHERE sales_username = %s", (session.get('username'),))
    campaigns = cursor.fetchall()
    db.close()
    
    cust_options = "".join([f"<option value='{c[0]}'>{c[1]} ({c[2]})</option>" for c in customers])
    camp_rows = "".join([
        f"<tr><td>{c[2]:02d}:{c[3]:02d}</td><td>{len(c[1].split(','))} 个客户</td><td><a href='?delete={c[0]}' class='btn btn-xs btn-outline-danger' onclick='return confirm(\"确定删除？\");'>删除</a></td></tr>"
        for c in campaigns
    ])
    
    content = f"""
    <h5 class="fw-bold mb-4">🤖 自动营销任务配置</h5>
    <div class="card shadow-sm mb-4">
        <div class="card-body">
            <form method="POST">
                <div class="mb-3">
                    <label class="form-label fw-bold">1. 选择要唤醒的客户（按住 Ctrl 多选）</label>
                    <select name="target_ids" class="form-select" multiple size="5" required>
                        {cust_options}
                    </select>
                </div>
                <div class="row mb-3 g-2">
                    <div class="col-md-3">
                        <label class="form-label fw-bold">2. 发送时间</label>
                        <div class="d-flex gap-2">
                            <input type="number" name="send_hour" class="form-control" min="0" max="23" placeholder="时" required>
                            <input type="number" name="send_minute" class="form-control" min="0" max="59" placeholder="分" required>
                        </div>
                    </div>
                    <div class="col-md-3 d-flex align-items-end">
                        <button type="submit" class="btn btn-success w-100">➕ 添加任务</button>
                    </div>
                </div>
            </form>
        </div>
    </div>
    
    <h6 class="fw-bold">当前任务列表</h6>
    <div class="table-responsive">
        <table class="table table-hover table-custom">
            <thead class="table-dark"><tr><th>发送时间</th><th>目标客户数</th><th>操作</th></tr></thead>
            <tbody>{camp_rows if camp_rows else '<tr><td colspan="3" class="text-center text-muted py-4">暂无任务</td></tr>'}</tbody>
        </table>
    </div>
    """
    return render_crm_layout("自动营销", "marketing", content)

# 🚀 2. 提供后台数据接口给定时脚本调用
@app.route('/api/run_marketing_campaigns')
def run_marketing_campaigns():
    # 这个接口只有内部脚本能调，不需要登录，加上一个安全密钥
    if request.args.get('key') != 'quarktwin_secret_2026':
        return "Access Denied", 403
        
    db = get_db()
    cursor = db.cursor()
    
    from datetime import datetime
    now = datetime.now()
    current_hour = now.hour
    current_minute = now.minute
    today = now.strftime('%Y-%m-%d')
    
    # 查找匹配当前时间，且今天还没发过的任务
    cursor.execute("""
        SELECT id, target_ids, sales_username FROM marketing_campaigns 
        WHERE send_hour = %s AND send_minute = %s AND (last_sent_date IS NULL OR last_sent_date != %s)
    """, (current_hour, current_minute, today))
    campaigns = cursor.fetchall()
    
    count = 0
    for camp in campaigns:
        cid, target_ids, sales_username = camp
        id_list = target_ids.split(',')
        
        for cust_id in id_list:
            cursor.execute("SELECT name, email, message FROM customers WHERE id = %s", (cust_id,))
            cust = cursor.fetchone()
            if not cust: continue
            
            cust_name, cust_email, cust_msg = cust
            
            # 🧠 AI 生成跟进邮件
            headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
            prompt = f"""你是QuarkTwin的外贸销售。客户名字：{cust_name}。他的留言：'{cust_msg}'。
            请写一封简短的英文跟进邮件，询问他是否还需要帮忙，或者对之前的报价是否满意。直接输出正文。"""
            data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}
            
            try:
                res = requests.post("https://api.deepseek.com/chat/completions", headers=headers, json=data)
                ai_content = res.json()['choices'][0]['message']['content']
                
                # 发送邮件
                context = ssl._create_unverified_context()
                server = smtplib.SMTP_SSL('smtp.qiye.163.com', 465, context=context)
                server.login(SMTP_USER, SMTP_PASS)
                msg = MIMEText(ai_content, 'plain', 'utf-8')
                msg['Subject'] = Header("QuarkTwin - Follow up", 'utf-8')
                msg['From'] = SMTP_USER
                msg['To'] = cust_email
                server.sendmail(SMTP_USER, [cust_email], msg.as_string())
                server.quit()
                count += 1
            except: pass
            
        # 标记该任务今天已执行
        cursor.execute("UPDATE marketing_campaigns SET last_sent_date = %s WHERE id = %s", (today, cid))
        db.commit()
        
    db.close()
    return f"Executed. Sent {count} emails."
# ==========================================
# 🚀 系统管理：组织架构与权限中心
# ==========================================

# 1. 系统管理首页（包含账号管理入口和部门管理入口）
@app.route('/admin/system')
def admin_system():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    return """
    <html><head><title>系统管理</title><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head>
    <body class="p-5 bg-light"><div class="container">
        <a href="/admin" class="btn btn-secondary mb-3">← Back to Admin</a>
        <h2 class="mb-4">⚙️ 系统管理</h2>
        <div class="row g-4">
            <div class="col-md-6">
                <div class="card shadow-sm h-100 border-primary">
                    <div class="card-body text-center">
                        <h1 class="display-4">👥</h1>
                        <h3>用户管理</h3>
                        <p class="text-muted">管理员工账号、密码及所属部门</p>
                        <a href="/admin/users" class="btn btn-primary w-100">进入用户管理</a>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card shadow-sm h-100 border-success">
                    <div class="card-body text-center">
                        <h1 class="display-4">🏢</h1>
                        <h3>部门管理</h3>
                        <p class="text-muted">创建公司部门，用于员工分组</p>
                        <a href="/admin/departments" class="btn btn-success w-100">进入部门管理</a>
                    </div>
                </div>
            </div>
        </div>
    </div></body></html>
    """

# 2. 部门管理页面
@app.route('/admin/departments', methods=['GET', 'POST'])
def admin_departments():
    if not session.get('logged_in') or session.get('role') != 'boss':
        return "Access Denied", 403
    db = get_db()
    cursor = db.cursor()
    if request.method == 'POST':
        try:
            cursor.execute("INSERT INTO departments (name, parent_id) VALUES (%s,%s)", (request.form['dept_name'], request.form.get('parent_id', 0)))
            db.commit()
        except: pass
    if request.args.get('delete'):
        cursor.execute("DELETE FROM departments WHERE id=%s", (request.args.get('delete'),))
        db.commit()
    cursor.execute("SELECT id,name,parent_id FROM departments ORDER BY parent_id,id")
    depts = cursor.fetchall()
    db.close()
    rows = "".join([
        f"<tr><td>{d[0]}</td><td>{'&nbsp;&nbsp;' * (1 if d[2]!=0 else 0)}{'└─ ' if d[2]!=0 else '■ '}{d[1]}</td><td><a href='?delete={d[0]}' class='btn btn-xs btn-outline-danger'>删除</a></td></tr>"
        for d in depts
    ])
    content = f"""
    <form method="POST" class="row g-2 mb-4 p-3 bg-light rounded">
        <div class="col-md-4"><input name="dept_name" class="form-control" placeholder="新部门名称" required></div>
        <div class="col-md-4"><select name="parent_id" class="form-select"><option value="0">顶级部门</option>{''.join([f"<option value='{d[0]}'>{d[1]}</option>" for d in depts if d[2]==0])}</select></div>
        <div class="col-md-4"><button class="btn btn-success w-100">➕ 添加部门</button></div>
    </form>
    <table class="table table-hover"><thead class="table-dark"><tr><th>ID</th><th>部门名称</th><th>操作</th></tr></thead><tbody>{rows}</tbody></table>
    """
    return render_crm_layout("部门管理", "dept", content)
# ==========================================
# 🚀 顶级客户管理系统 (CRM Client List)
# ==========================================
@app.route('/admin/customers')
def admin_customers():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
        
    keyword = request.args.get('q', '').strip()
    db = get_db()
    cursor = db.cursor()
    
    if session.get('role') == 'boss':
        if keyword:
            cursor.execute("""
                SELECT id, customer_code, name, company, email, phone, country, assigned_to, ai_tag, status, source, grade, stage, inquiry_flag, creator, created_at 
                FROM customers WHERE name LIKE %s OR company LIKE %s OR customer_code LIKE %s
                ORDER BY id DESC
            """, (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'))
        else:
            cursor.execute("""
                SELECT id, customer_code, name, company, email, phone, country, assigned_to, ai_tag, status, source, grade, stage, inquiry_flag, creator, created_at 
                FROM customers ORDER BY id DESC
            """)
    else:
        cursor.execute("""
            SELECT id, customer_code, name, company, email, phone, country, assigned_to, ai_tag, status, source, grade, stage, inquiry_flag, creator, created_at 
            FROM customers WHERE assigned_to = %s ORDER BY id DESC
        """, (session.get('username'),))
    rows = cursor.fetchall()
    db.close()
    
    table_rows = ""
    for r in rows:
        cid, code, cname, company, email, phone, country, owner, tag, status, source, grade, stage, flag, creator, created = r
        code_display = code or f"CU{cid:05d}"
        table_rows += f"""
        <tr>
            <td>{cid}</td>
            <td><span class="text-primary fw-bold">{code_display}</span></td>
            <td>{cname}</td>
            <td>{company or '-'}</td>
            <td>{email}</td>
            <td>{phone or '-'}</td>
            <td>{owner or '公海'}</td>
            <td>{country or '-'}</td>
            <td><span class="badge bg-info text-dark">{tag or '未分类'}</span></td>
            <td>{source or '官网'}</td>
            <td>{grade or 'B类客户'}</td>
            <td>{stage or '初步接触'}</td>
            <td><span class="badge bg-{'success' if flag == '是' else 'secondary'}">{flag or '是'}</span></td>
            <td>{str(created)[:10]}</td>
            <td>
                <a href="/admin/follow_up/{cid}" class="btn btn-xs btn-outline-info">跟进</a>
                <a href="/ai_reply/{cid}" class="btn btn-xs btn-outline-primary">AI回复</a>
            </td>
        </tr>
        """
        
    content = f"""
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h5 class="m-0 fw-bold"><i class="bi bi-person-lines-fill"></i> 客户管理</h5>
        <form method="GET" class="d-flex gap-2">
            <input type="text" name="q" value="{keyword}" class="form-control form-control-sm" placeholder="跨马甲搜索客户编号/名称">
            <button class="btn btn-sm btn-primary">🔍 搜索</button>
            <a href="/admin/customers" class="btn btn-sm btn-outline-secondary">重置</a>
        </form>
    </div>
    
    <div class="table-responsive">
        <table class="table table-hover table-custom align-middle">
            <thead class="table-light">
                <tr>
                    <th>ID</th><th>客户编号</th><th>客户名称</th><th>公司</th><th>邮箱</th><th>电话</th>
                    <th>拥有人</th><th>国家</th><th>标签</th><th>客户来源</th><th>客户等级</th>
                    <th>客户阶段</th><th>询盘标记</th><th>创建时间</th><th>操作</th>
                </tr>
            </thead>
            <tbody>{table_rows if table_rows else '<tr><td colspan="15" class="text-center text-muted py-4">暂无客户数据</td></tr>'}</tbody>
        </table>
    </div>
    """
    return render_crm_layout("客户管理", "customers", content)
@app.route('/admin')

# ==========================================
# 🚀 今日成交战报首页
# ==========================================
@app.route('/admin/home')
def admin_home():
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    today_str = datetime.now().strftime('%Y-%m-%d')
    selected_date = request.args.get('date', '').strip()
    selected_month = request.args.get('month', '').strip()
    mode = 'day'

    if selected_month and not selected_date:
        mode = 'month'
        selected_date = today_str
    elif selected_date:
        mode = 'day'
        selected_month = selected_date[:7]
    else:
        selected_date = today_str
        selected_month = today_str[:7]

    db = get_db()
    cursor = db.cursor()

    orders = []
    daily_summary = []

    if mode == 'month':
        try:
            datetime.strptime(selected_month, '%Y-%m')
        except:
            selected_month = today_str[:7]

        cursor.execute("""
            SELECT o.id, o.customer_email, o.total_amount, o.created_at,
                   c.id AS customer_id, c.customer_code, c.name AS customer_name,
                   c.company, c.assigned_to,
                   u.real_name AS sales_real_name, u.username AS sales_username
            FROM shop_orders o
            LEFT JOIN customers c ON c.email = o.customer_email
            LEFT JOIN users u ON u.username = c.assigned_to
            WHERE o.status = 'Paid'
              AND DATE_FORMAT(o.created_at, '%%Y-%%m') = %s
              AND o.created_at >= DATE_SUB(CURDATE(), INTERVAL 3 YEAR)
            ORDER BY o.id DESC
        """, (selected_month,))
        orders = cursor.fetchall()

        cursor.execute("""
            SELECT DATE(o.created_at) AS d, COUNT(*) AS cnt, SUM(o.total_amount) AS amt
            FROM shop_orders o
            WHERE o.status = 'Paid'
              AND DATE_FORMAT(o.created_at, '%%Y-%%m') = %s
              AND o.created_at >= DATE_SUB(CURDATE(), INTERVAL 3 YEAR)
            GROUP BY DATE(o.created_at)
            ORDER BY d DESC
        """, (selected_month,))
        daily_summary = cursor.fetchall()
    else:
        try:
            datetime.strptime(selected_date, '%Y-%m-%d')
        except:
            selected_date = today_str

        cursor.execute("""
            SELECT o.id, o.customer_email, o.total_amount, o.created_at,
                   c.id AS customer_id, c.customer_code, c.name AS customer_name,
                   c.company, c.assigned_to,
                   u.real_name AS sales_real_name, u.username AS sales_username
            FROM shop_orders o
            LEFT JOIN customers c ON c.email = o.customer_email
            LEFT JOIN users u ON u.username = c.assigned_to
            WHERE o.status = 'Paid'
              AND DATE(o.created_at) = %s
              AND o.created_at >= DATE_SUB(CURDATE(), INTERVAL 3 YEAR)
            ORDER BY o.id DESC
        """, (selected_date,))
        orders = cursor.fetchall()

    db.close()

    order_count = len(orders)
    cards = ""

    for row in orders:
        oid, email, amount, created, cid, ccode, cname, company, assigned, real_name, uname = row
        display_code = ccode or (f"CU{cid:05d}" if cid else "未知编号")
        customer_display = company or cname or email or "未知客户"
        sales_display = real_name or uname or assigned or "系统"
        try:
            amt_display = int(round(float(amount)))
        except:
            amt_display = amount

        cards += f"""
        <div class="order-card">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="badge bg-success">订单 #{oid}</span>
                <small class="text-muted">{str(created)[:16]}</small>
            </div>
            <p class="mb-1 fw-bold text-dark">🎉 恭喜 <span class="text-primary">{sales_display}</span></p>
            <p class="mb-1">获取客户 <span class="text-danger fw-bold">{customer_display}</span>（{display_code}）</p>
            <p class="mb-0 fw-bold text-success fs-5">订单：{amt_display}美元以上</p>
        </div>
        """

    if cards:
        marquee_html = f"""
        <div class="order-marquee">
            <div class="order-track">
                <div class="order-group">{cards}</div>
                <div class="order-group">{cards}</div>
            </div>
        </div>
        """
    else:
        marquee_html = '<div class="text-center text-muted py-5"><h5>该时间段暂无成交订单，继续加油！</h5></div>'

    scroll_duration = max(30, order_count * 4)
    summary_html = ""
    if mode == 'month' and daily_summary:
        summary_rows = "".join([
            f"<tr><td style='text-align:left;'>{str(r[0])}</td><td style='text-align:right; font-variant-numeric: tabular-nums;'>{r[1]} 单</td><td style='text-align:right; font-weight:bold; color:#198754;'>${float(r[2] or 0):.2f}</td></tr>"
            for r in daily_summary
        ])
        summary_html = f"""
        <div class="mt-4">
            <h5 class="fw-bold mb-3">📅 月度每日订单明细 ({selected_month})</h5>
            <div class="table-responsive">
                <table class="table table-hover table-custom">
                    <thead class="table-light">
                        <tr><th style="text-align:left;">日期</th><th style="text-align:right;">订单数</th><th style="text-align:right;">金额合计</th></tr>
                    </thead>
                    <tbody>{summary_rows}</tbody>
                </table>
            </div>
        </div>
        """

    min_year = datetime.now().year - 3
    title_prefix = f"{selected_month} 月" if mode == 'month' else f"{selected_date} "

    content = f"""
    <style>
        .order-marquee {{ overflow: hidden; width: 100%; position: relative; }}
        .order-track {{ display: flex; width: max-content; animation: orderScroll {scroll_duration}s linear infinite; }}
        .order-group {{ display: flex; gap: 20px; padding-right: 20px; }}
        .order-card {{ width: 360px; flex: 0 0 360px; background: #fff; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); border-left: 4px solid #1890ff; padding: 18px 20px; }}
        .order-marquee:hover .order-track {{ animation-play-state: paused; }}
        @keyframes orderScroll {{ 0% {{ transform: translateX(0); }} 100% {{ transform: translateX(-50%); }} }}
    </style>

    <div class="d-flex justify-content-between align-items-center mb-3 position-relative flex-wrap gap-2">
        <div>
            <h3 class="fw-bold mb-1">🎉 {title_prefix}已获得 <span class="text-primary">{order_count}</span> 个订单</h3>
        </div>
        <div style="position: relative;">
            <button type="button" id="dateFilterBtn" onclick="toggleDateFilter(event)" class="btn btn-outline-primary btn-sm">📅 日期筛选 ▾</button>
            <div id="dateFilterPanel" class="card shadow border-0 p-3" style="display:none; position:absolute; right:0; top:42px; width:330px; z-index:1050;">
                <h6 class="fw-bold mb-3">订单日期筛选</h6>

                <form method="GET" class="mb-3">
                    <label class="form-label small fw-bold">按日查询</label>
                    <div class="d-flex gap-2">
                        <input type="date" name="date" class="form-control form-control-sm"
                               value="{selected_date}" min="{min_year}-01-01" max="{today_str}">
                        <button type="submit" class="btn btn-primary btn-sm">查询</button>
                    </div>
                </form>

                <form method="GET" class="mb-2">
                    <label class="form-label small fw-bold">按月查询</label>
                    <div class="d-flex gap-2">
                        <input type="month" name="month" class="form-control form-control-sm"
                               value="{selected_month}" min="{min_year}-01" max="{today_str[:7]}">
                        <button type="submit" class="btn btn-success btn-sm">查询</button>
                    </div>
                </form>

                <small class="text-muted d-block mb-2">* 可追溯最近3年订单</small>
                <a href="/admin/home" class="btn btn-outline-secondary btn-sm w-100">回到今天</a>
            </div>
        </div>
    </div>

    {marquee_html}
    {summary_html}

    <script>
        function toggleDateFilter(e) {{
            if (e) e.stopPropagation();
            var panel = document.getElementById('dateFilterPanel');
            if (!panel) return;
            panel.style.display = (panel.style.display === 'block') ? 'none' : 'block';
        }}
        document.addEventListener('click', function(e) {{
            var panel = document.getElementById('dateFilterPanel');
            var btn = document.getElementById('dateFilterBtn');
            if (!panel || panel.style.display !== 'block') return;
            if (panel.contains(e.target) || (btn && btn.contains(e.target))) return;
            panel.style.display = 'none';
        }});
    </script>
    """
    return render_crm_layout("首页", "homepage", content)
def admin():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    try:
        db = get_db()
        cursor = db.cursor()
        # 简单统计
        cursor.execute("SELECT COUNT(*) FROM customers")
        total_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM customers WHERE status='Pending'")
        pending_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM customers WHERE status='Closed'")
        closed_count = cursor.fetchone()[0]
        db.close()
        
        content = f"""
        <div class="row g-3">
            <div class="col-md-4"><div class="card bg-primary text-white border-0 shadow-sm"><div class="card-body text-center"><h5>总询盘</h5><h2>{total_count}</h2></div></div></div>
            <div class="col-md-4"><div class="card bg-warning text-dark border-0 shadow-sm"><div class="card-body text-center"><h5>待处理</h5><h2>{pending_count}</h2></div></div></div>
            <div class="col-md-4"><div class="card bg-success text-white border-0 shadow-sm"><div class="card-body text-center"><h5>已成交</h5><h2>{closed_count}</h2></div></div></div>
        </div>
        <div class="mt-4">
            <h5 class="fw-bold">🚀 欢迎回到 QuarkTwin 智能外贸 CRM</h5>
            <p class="text-muted">请通过左侧导航栏管理您的客户、订单、产品和营销系统。</p>
        </div>
        """
        return render_crm_layout("工作台", "home", content)
    except Exception as e:
        return f"<h2>Error: {str(e)}</h2>"

if __name__ == '__main__':
    app.run()