---
name: cichang-dynamics-export
description: 导出磁场（cichang.net）诺言社区会员的全部动态为markdown文档（含图片下载）。当用户要求下载/导出/抓取磁常社区某个会员的动态、帖子、帖子记录时触发。输入会员ID即可批量抓取全部动态+图片并生成结构化markdown文件。
category: 其他自建
author: 荷荷
type: 数据抓取
---

# 磁常社区动态导出技能

将磁常（诺言）社区指定会员的所有动态**批量导出为结构化 Markdown 文档，包含动态中的全部图片**。

## 触发条件

- 用户要求导出/下载/抓取/备份磁常（诺言）社区的**个人动态**
- 用户提供了**会员ID**（或会员名 + 社区信息）
- 关键词：导出动态、下载帖子、社区动态备份、抓取社区内容

## 前置依赖

- **agent-browser** 已全局安装（`npm install -g agent-browser`）
- 浏览器已登录磁常社区（m.cichang.net），且登录状态有效
- Python 3.x（用于解析和生成 markdown）

## 核心工作流

### Step 0：参数确认

从用户获取：
1. **会员名**（可选，会员ID的友好别名）
2. **会员ID**（User ID格式，如 `5b3c114c7226f4063ca697e5`，或数字ID如 `357768`）
3. **社区ID**（可选，默认 `595312894dd6a31af80a80d5` 诺言社区）
4. **输出目录**（可选，默认 workspace 根目录）
5. **是否下载图片**（默认是）

> 💡 **提示**：如果用户只提供会员名，可通过 Step 0.5 自动查询会员ID。

### Step 0.5：根据会员名查询会员ID（可选）

当用户只提供会员名时，需要先查询获取会员ID：

**方法1：通过浏览器搜索**
```bash
agent-browser --headed --session cichang_search open "https://m.cichang.net/community/{communityId}"
# 在页面中点击搜索入口，搜索会员名
# 从搜索结果或用户主页URL中提取会员ID
```

**方法2：通过用户帖子页面**
如果知道用户近期发过帖子，可以：
1. 在帖子中找到用户链接
2. 链接格式：`/community/{communityId}/profile/{userId}`
3. 从URL中提取会员ID

**会员ID格式说明**：
- User ID格式：`5b3c114c7226f4063ca697e5`（24位十六进制字符串）
- 数字ID：`357768`（纯数字）
- 两种格式都可用于访问用户主页

### Step 1：启动浏览器并进入社区页面

```bash
agent-browser --headed --session cichang_export open "https://m.cichang.net/community/{communityId}"
```

等待加载完成后检查是否在**个人主页**。如果跳转到登录页：
- 提示用户手动扫码/账号密码登录
- 登录成功后重新打开 URL

### Step 2：导航到动态列表页

点击「动态」tab 进入动态列表：

```javascript
(function() {
  var links = Array.from(document.querySelectorAll('a'));
  var link = links.find(function(e) { return e.textContent.includes('动态'); });
  if(link){ link.click(); return 'clicked'; }
  return 'not found';
})()
```

执行方式：写入 `.js` 文件 → base64 编码 → `agent-browser eval -b` 执行。

### Step 3：保存第1页（文本 + 图片）

```bash
# 文本
agent-browser --session cichang_export get text body > {output_dir}/page_001.txt

# 图片URL（通过JS提取background-image）
agent-browser --session cichang_export eval -b <extract_images_base64> > {output_dir}/page_images_001.json
```

**图片提取原理**：
- 磁常社区的动态图片**不是 `<img>` 标签**，而是通过 CSS `background-image` 加载
- 图片存储在七牛云 CDN：`magnet-file.qn.cichang.net`
- `scripts/extract_images.js` 遍历所有元素的计算样式，提取非 SVG 的 `background-image` URL
- 同时也检查 `<img>` 标签中排除头像/图标后的实际照片

### Step 4：逐页翻页并保存（文本 + 图片）

使用增强版脚本 `batch_scrape_with_images.ps1`，每页同时输出两个文件：
- `page_NNN.txt` — 页面文本内容
- `page_images_NNN.json` — 该页所有图片的 URL 列表

#### 翻页 JS (`scripts/click_next.js`)

```javascript
(function(){
  var btns = document.querySelectorAll("button");
  var nextBtn = btns[btns.length - 1];
  if (nextBtn && !nextBtn.disabled) {
    nextBtn.click();
    return "clicked next page";
  }
  return "no next button or disabled";
})()
```

**关键要点**：
- 必须用 IIFE 或 `var`，**禁止顶层 `const`/`let`**（多次 eval 冲突）
- 分页按钮：`querySelectorAll("button")` 的**最后一个**
- 分页指示器：`span.m-x-20.f18`
- 每次翻页后等待 **4 秒**

#### 增强版批量脚本 (`scripts/batch_scrape_with_images.ps1`)

核心循环逻辑：

```powershell
for ($i = 2; $i -le $maxPages; $i++) {
    # 1. 点击下一页
    # 2. 等待 4 秒渲染
    # 3. 保存文本 → page_NNN.txt
    # 4. 提取图片URL → page_images_NNN.json
}
```

PowerShell 注意事项：
- 变量名避免 `$line`, `$pad`, `$f` → 用 `$ln`, `$p` 等
- 路径用 `Join-Path` 拼接
- JS 通过 `[System.IO.File]::ReadAllText` 读取后 base64 编码传入

### Step 5：下载图片到本地（可选但推荐）

```bash
python scripts/download_images.py \
  --json-dir {output_dir} \
  --image-output-dir {output_dir}/images/
```

- 从 `page_images_*.json` 中读取图片 URL
- 下载到 `{output_dir}/images/` 目录
- 文件命名格式：`p{页码}_{序号}.{ext}`（如 `p001_00.png`）
- 支持 jpg/png/gif/webp，自动识别扩展名
- 内置 3 次重试 + SSL 兼容处理

### Step 6：Python 解析生成 Markdown（含图片嵌入）

```bash
python scripts/build_markdown.py \
  --input-dir {output_dir} \
  --output {output_dir}/{会员名}_诺言社区_全部动态.md \
  --name {会员名} \
  --member-id {会员ID} \
  --image-dir {output_dir} \
  --image-output-dir {output_dir}/images/
```

**输出效果**（每条动态的结构）：

```markdown
### 【1】2026-04-20 21:26 #喜欢长谈的北京伙伴看过来！#

<!-- images -->
![动态图片](images/p001_00.png)
<!-- /images -->

发起《畅谈·长谈》线下活动...

📊 互动: 1 / 3 / 6

---
```

**解析策略**：
1. 按 `YYYY-MM-DD HH:MM` 正则识别新动态起始
2. `#标签#` 格式的行作为标签
3. 连续纯数字行作为互动数据
4. 其余归入正文
5. 前200字符 MD5 去重（相邻页面可能重叠）
6. 图片按页码关联到对应动态中

## 完整文件清单

```
cichang-dynamics-export/
├── SKILL.md                          # 本文件
├── scripts/
│   ├── click_next.js                 # 翻下一页（IIFE）
│   ├── click_prev.js                 # 翻上一页（IIFE）
│   ├── click_dynamic.js              # 点击「动态」tab
│   ├── check_page.js                 # 读取当前页码
│   ├── extract_images.js             # 提取当前页图片URL（background-image）
│   ├── batch_scrape.ps1              # 仅文本版批量翻页
│   ├── batch_scrape_with_images.ps1  # 文本+图片版批量翻页 ⭐推荐
│   ├── retry_page.ps1                # 单页重试
│   ├── download_images.py            # 批量下载图片到本地
│   └── build_markdown.py             # 解析+Markdown生成（支持图片嵌入）
└── references/
    └── troubleshooting.md            # 排障指南
```

## 踩坑经验（实战验证）

| # | 问题 | 方案 |
|---|------|------|
| 1 | JS `const` 多次 eval 报重复声明 | **必须 IIFE 包装或用 `var`** |
| 2 | PowerShell `$var` 双引号内泄露 | 字符串拼接 `'text'+$var+'text'` |
| 3 | 翻页等待不足导致空白页 | **等待 4 秒** |
| 4 | 分页按钮无 id/class | `querySelectorAll("button")` 取最后元素 |
| 5 | 登录态长时间操作过期 | 超10分钟提醒用户确认 |
| 6 | `get text body` 无图片 | 图片是 **CSS background-image**，需额外 `extract_images.js` |
| 7 | 图片存储在七牛云 CDN | 需带 Referer 头下载，否则可能403 |

## 错误处理

| 错误 | 处理 |
|------|------|
| 页面跳转到登录页 | 提示扫码登录 |
| 翻页按钮 disabled | 到末尾，停止 |
| 页面 < 100 字符 | 重试该页 |
| JS eval SyntaxError | 改用 IIFE 版本 |
| 图片下载失败(403) | 检查 Referer 头，增加重试次数 |
