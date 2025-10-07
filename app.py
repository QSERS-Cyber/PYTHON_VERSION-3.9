from flask import Flask, render_template, request, redirect, url_for, make_response, send_file
import qrcode
import io
import sqlite3
import uuid
import os

app = Flask(__name__)
app.secret_key = 'teacher-vote-2025-gq'

# 初始化数据库
def init_db():
    conn = sqlite3.connect('votes.db')
    c = conn.cursor()
    c.execute('''
    CREATE TABLE IF NOT EXISTS vote_records (
        user_id TEXT,
        group_name TEXT,
        candidate TEXT,
        PRIMARY KEY (user_id, group_name)
    )
    ''')
    c.execute('''
    CREATE TABLE IF NOT EXISTS vote_results (
        group_name TEXT,
        candidate TEXT,
        votes INTEGER DEFAULT 0
    )
    ''')
    conn.commit()
    conn.close()

init_db()

# 提取教师分组数据
head_teachers = [
    "周终生", "刘荣晖", "张岚卓", "马真", "孙静", 
    "陈宝琳", "杨乐", "王萍", "李欢", "翟勇", 
    "杨东振", "陈风春", "王会勇", "高孟启", "盛龙文", "刘成峰"
]

subject_teachers = {
    "语文": ["李祎", "刘荣晖", "张岚卓", "胡霞徽", "武璇", "李亚静", "赵瑞平", "柴昱均", "李钰"],
    "数学": ["黄伟亮", "刁新宇", "张梦珂", "杨乐", "陈亚彩", "李欢", "杜风华", "徐瑶", "陈银龙"],
    "英语": ["齐艳好", "彭雅维", "刘萍", "王萍", "许炜星", "陈佳", "陈风春", "李璞", "梁璐"],
    "物理": ["杨东振", "魏秋媛", "王信春", "李香生", "魏秋媛", "王信春", "翟勇", "王信春", "翟勇", "杨东振", "张泽林", "张泽林", "翟勇", "杨东振"],
    "化学": ["孙静", "王朝红", "翟瑶", "桑慧敏", "孙静", "王朝红", "翟瑶", "孙静", "王朝红", "桑慧敏", "盛龙文", "桑慧敏", "盛龙文", "刘成峰"],
    "生物": ["张倩", "李彩彩", "高明阁", "范长丽", "吕晴阳", "李彩彩", "吕晴阳", "杨丰菊"],
    "政治": ["周终生", "陈宝琳", "周终生", "周终生", "陈宝琳"],
    "历史": ["李坤", "武雪睿", "马真", "夏秀珍", "袁垚鑫", "刘乐"],
    "地理": ["陈长喜", "王会勇", "王鹏"],
    "体育": ["袁飞", "高孟启"],
    "音/美": ["张伟/王凡", "江瑞雨"],
    "计": ["王贝", "江瑞雨"],
    "心理": ["方馨悦"]
}

all_groups = {"班主任组": head_teachers}
all_groups.update(subject_teachers)

# 生成投票二维码
@app.route('/qr')
def generate_qr():
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(url_for('index', _external=True))
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    return send_file(img_io, mimetype='image/png')

# 首页：分组选择
@app.route('/')
def index():
    return render_template('index.html', groups=list(all_groups.keys()))

# 投票页：选择候选人
@app.route('/vote/<group>')
def vote_page(group):
    if group not in all_groups:
        return "分组不存在", 404
    candidates = all_groups[group]
    return render_template('vote.html', group=group, candidates=candidates)

# 提交投票（防刷票）
@app.route('/submit_vote', methods=['POST'])
def submit_vote():
    group = request.form['group']
    candidate = request.form['candidate']
    user_id = request.cookies.get('user_id') or str(uuid.uuid4())

    conn = sqlite3.connect('votes.db')
    c = conn.cursor()
    c.execute('SELECT * FROM vote_records WHERE user_id = ? AND group_name = ?', (user_id, group))
    if c.fetchone():
        conn.close()
        return "您已在该组投过票", 400

    c.execute('INSERT INTO vote_records (user_id, group_name, candidate) VALUES (?, ?, ?)', (user_id, group, candidate))
    c.execute('INSERT OR IGNORE INTO vote_results (group_name, candidate) VALUES (?, ?)', (group, candidate))
    c.execute('UPDATE vote_results SET votes = votes + 1 WHERE group_name = ? AND candidate = ?', (group, candidate))
    conn.commit()
    conn.close()

    response = make_response(redirect(url_for('thank_you')))
    response.set_cookie('user_id', user_id, max_age=86400)
    return response

# 投票成功页
@app.route('/thank_you')
def thank_you():
    return render_template('thank_you.html')

# 结果统计页
@app.route('/results')
def results():
    conn = sqlite3.connect('votes.db')
    c = conn.cursor()
    c.execute('SELECT group_name, candidate, votes FROM vote_results ORDER BY group_name, votes DESC')
    results = c.fetchall()
    conn.close()

    result_dict = {}
    for group, candidate, votes in results:
        if group not in result_dict:
            result_dict[group] = []
        result_dict[group].append((candidate, votes))
    return render_template('results.html', results=result_dict)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)