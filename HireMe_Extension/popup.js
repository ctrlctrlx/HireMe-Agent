function extractJobDetails() {
  const safeGet = (sel) => {
    try {
      const el = document.querySelector(sel);
      return el ? el.innerText.trim() : "";
    } catch (e) {
      return "";
    }
  };

  const url = window.location.href;

  // ── 基础数据（兜底默认值）────────────────────────────────────────────
  let data = {
    platform:     "通用抓取",
    title:        document.title || safeGet("h1") || window.location.hostname,
    salary:       "见详情",
    company:      "见详情",
    location:     "见详情",
    requirements: "",
  };

  // ── 特定平台解析（找不到则保留默认值）──────────────────────────────────
  try {
    if (url.includes("zhipin.com")) {
      data.platform     = "Boss直聘";
      data.title        = safeGet("h1") || data.title;
      data.salary       = safeGet(".salary") || data.salary;
      data.company      = safeGet(".sider-company .name") || safeGet(".company-info a") || data.company;
      data.location     = safeGet(".location-address") || data.location;
      data.requirements = safeGet(".job-sec-text");

    } else if (url.includes("zhaopin.com")) {
      data.platform     = "智联招聘";
      data.title        = safeGet(".summary-plane__title") || safeGet(".job-name") || data.title;
      data.salary       = safeGet(".summary-plane__info--detail") || safeGet(".job-salary") || data.salary;
      data.company      = safeGet(".company__title") || safeGet(".company-name") || data.company;
      data.requirements = safeGet(".describtion__detail-content") || safeGet(".job-detail");

    } else if (url.includes("liepin.com")) {
      data.platform     = "猎聘";
      data.title        = safeGet(".name-box .name") || safeGet("h1") || data.title;
      data.salary       = safeGet(".name-box .salary") || data.salary;
      data.company      = safeGet(".company-info-container .company-name") || data.company;
      data.requirements = safeGet(".job-intro-container");
    }
  } catch (err) {
    // 忽略特定平台的报错，直接进入兜底
  }

  // ── 终极降维兜底（防崩溃）──────────────────────────────────────────
  if (!data.requirements || data.requirements.length < 10) {
    data.platform += " (启用AI兜底模式)";
    let rawText = document.body ? document.body.innerText : (document.documentElement.innerText || "");
    rawText = rawText.replace(/\s+/g, ' ').substring(0, 3000);
    data.requirements = "【网页原始内容，请AI自动解析以下信息】：\n" + rawText;
  }

  return data;
}

document.getElementById("extractBtn").addEventListener("click", async () => {
  const btn    = document.getElementById("extractBtn");
  const status = document.getElementById("status");

  status.className = "";
  status.textContent = "正在提取...";
  btn.disabled = true;

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    // 防止在系统级页面报错
    if (tab.url.startsWith("edge://") || tab.url.startsWith("chrome://")) {
      status.className = "error";
      status.textContent = "❌ 无法在此类页面抓取";
      btn.disabled = false;
      return;
    }

    const [{ result }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func:   extractJobDetails,
    });

    // 放宽拦截条件，只要有结果就行，不再死抠 title
    if (!result) {
      status.className = "error";
      status.textContent = "⚠️ 页面数据提取失败，请确保页面已加载完毕。";
      btn.disabled = false;
      return;
    }

    const payload = { ...result, url: tab.url };

    const resp = await fetch("http://localhost:5000/add_job", {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify(payload),
    });

    if (resp.ok) {
      status.className = "success";
      status.textContent = `✅ 成功发送！(${result.platform})`;
    } else {
      status.className = "error";
      status.textContent = "❌ 失败：请检查 Python 接收器状态。";
    }
  } catch (err) {
    status.className = "error";
    status.textContent = "❌ 发生异常：" + err.message;
  } finally {
    btn.disabled = false;
  }
});