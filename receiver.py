from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os

app = Flask(__name__)
CORS(app)

DATA_FILE = 'collected_jobs.json'


@app.route('/add_job', methods=['POST'])
def add_job():
    job_data = request.json

    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            jobs = json.load(f)
    else:
        jobs = []

    # ── 基于 URL 去重 ────────────────────────────────────────────────────
    incoming_url = job_data.get('url', '')
    if incoming_url and any(job.get('url') == incoming_url for job in jobs):
        print(f"⚠️ 拦截重复岗位: {job_data.get('title', '未知')} - {job_data.get('company', '未知')}")
        return jsonify({"status": "ignored", "msg": "该岗位已存在于分析池中"})

    jobs.append(job_data)

    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)

    print(f"📥 成功接收岗位: {job_data.get('title', '未知岗位')} - {job_data.get('company', '未知公司')}")

    return jsonify({"status": "success", "msg": "岗位已加入分析池"})


if __name__ == '__main__':
    app.run(port=5000)
