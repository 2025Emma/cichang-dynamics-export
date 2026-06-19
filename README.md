# 磁场社区动态导出工具

> 一键批量导出磁场（cichang.net）诺言社区任意会员的全部动态，生成结构化 Markdown 文档，图片自动下载到本地。

## 这是什么？

磁场社区（诺言）是一个私密会员社区，网页版不支持批量导出。这个工具可以：

- 🚀 **自动翻页**抓取指定会员的全部历史动态
- 📸 **自动下载**动态中的所有图片到本地
- 📝 **生成 Markdown** 文档，按时间排序、带标签和互动数据

导出效果示例：

```markdown
### [1] 2026-04-20 21:26 #喜欢长谈的北京伙伴看过来！#

![动态图片](images/p001_00.png)

发起《畅谈·长谈》线下活动...

📊 互动: 1 转发 / 3 评论 / 6 赞
---
```

## 🚀 在 WorkBuddy 中使用（推荐，最简单）

本工具是一个 **WorkBuddy Skill**，装好就能对话式使用，无需手动敲命令。

### 第 1 步：安装 WorkBuddy

下载并安装 WorkBuddy：

👉 [https://www.codebuddy.cn/fission/?inviteCode=z9txsq0f0fipxay](https://www.codebuddy.cn/fission/?inviteCode=z9txsq0f0fipxay)

### 第 2 步：获取你的会员 ID

1. 用电脑浏览器访问磁场社区：`https://m.cichang.net/community/595312894dd6a31af80a80d5`
2. 微信扫码登录
3. 进入你**自己的个人主页**，浏览器地址栏 URL 形如：
   ```
   https://m.cichang.net/community/595312894dd6a31af80a80d5/profile/357768
   ```
4. 复制 `/profile/` 后面的那串数字（例如 `357768`）—— 这就是你的会员 ID

### 第 3 步：在 WorkBuddy 中运行

在 WorkBuddy 对话框输入以下内容（把会员 ID 换成你自己的）：

```
请通过 Chrome 浏览器，访问 https://m.cichang.net/community/595312894dd6a31af80a80d5，
找到会员 ID 为 357768 的用户，把她所有的动态都导出为 Markdown 文件（含图片下载）。
```

然后等一会儿，AI 会自动帮你翻页、下载图片、生成 Markdown 文件。

> ⚠️ **提示**：如果数据量大（几百条动态），中间可能需要你再次扫码登录。看到扫码提示就扫一下，AI 会接着继续干活。

### 拓展玩法

同样的方法，你也可以导出其他社区（如小鹅通、得到等）你有权限查看的内容。只要有网页版，告诉 AI 就行。

---

## 🛠 高级用法：命令行直接使用

如果你想自己手动跑脚本，下面是完整步骤。

### 安装前准备

你需要先装好以下工具：

| 工具 | 作用 | 安装方式 |
|------|------|----------|
| **Python 3.x** | 解析数据、生成 Markdown | [python.org](https://python.org) 下载安装 |
| **Node.js** | 运行 agent-browser | [nodejs.org](https://nodejs.org) 下载安装（自带 npm） |
| **agent-browser** | 控制浏览器自动翻页 | 装好 Node.js 后在终端输入下面命令 |

## 安装步骤

### 第 1 步：下载本项目

打开终端（Mac）或 PowerShell（Windows），输入：

```bash
git clone https://github.com/2025Emma/cichang-dynamics-export.git
cd cichang-dynamics-export
```

> 没装 Git？去 [git-scm.com](https://git-scm.com) 下载。或者直接点 GitHub 页面上的绿色 "Code" 按钮 → Download ZIP，解压后进入文件夹。

### 第 2 步：安装 agent-browser

```bash
npm install -g agent-browser
```

验证安装成功：

```bash
agent-browser --version
```

如果显示版本号，就装好了。

### 第 3 步：登录磁场社区

agent-browser 需要你已经在浏览器里登录过磁场社区（`m.cichang.net`）。打开 Chrome 浏览器，访问磁场社区并用微信扫码登录一次即可。

> ⚠️ **注意**：登录状态会过期。如果抓取过程中提示需要登录，重新扫码就行。

## 怎么用

整个过程分 6 步，我们用一个例子演示。假设你要导出会员「张三」（会员ID: `357768`）的全部动态。

### Step 1：启动浏览器，进入社区

```bash
agent-browser --headed --session cichang_export open "https://m.cichang.net/community/595312894dd6a31af80a80d5"
```

这会打开一个浏览器窗口。如果跳转到登录页，扫码登录后再重新执行上面命令。

### Step 2：进入会员主页

在浏览器中点击进入目标会员的主页，或者直接打开：

```bash
agent-browser --headed --session cichang_export open "https://m.cichang.net/community/595312894dd6a31af80a80d5/profile/357768"
```

> 把 `357768` 换成你要导出的人的会员ID。

### Step 3：点击「动态」标签页

```bash
agent-browser --session cichang_export eval -b "$(cat scripts/click_dynamic.js | base64)"
```

浏览器会点击「动态」标签，进入动态列表。

### Step 4：批量翻页抓取（文本 + 图片）

在终端中创建一个输出目录，然后运行批量脚本：

```bash
# Mac / Linux
mkdir -p ./output
powershell -ExecutionPolicy Bypass -File scripts/batch_scrape_with_images.ps1 -SessionName cichang_export -OutputDir ./output -MaxPages 50

# Windows PowerShell
mkdir output
powershell -ExecutionPolicy Bypass -File scripts/batch_scrape_with_images.ps1 -SessionName cichang_export -OutputDir .\output -MaxPages 50
```

- `-MaxPages 50`：最多抓 50 页，按需调整。一页大约 15 条动态。
- 脚本会自动翻页，每页生成两个文件：`page_001.txt`（文本）和 `page_images_001.json`（图片URL）

> 💡 **Mac 用户注意**：需要先装 PowerShell。`brew install powershell`

### Step 5：下载图片到本地

```bash
python scripts/download_images.py --json-dir ./output --output-dir ./output/images
```

图片会保存到 `output/images/` 目录，文件名格式：`p001_00.jpg`（第1页第1张）。

### Step 6：生成 Markdown 文档

```bash
python scripts/build_markdown.py \
  --input-dir ./output \
  --output ./output/张三_诺言社区_全部动态.md \
  --name 张三 \
  --member-id 357768 \
  --image-dir ./output \
  --image-output-dir ./output/images
```

搞定！打开 `output/张三_诺言社区_全部动态.md` 就能看到全部动态了。

## 文件说明

```
cichang-dynamics-export/
├── README.md                         # 本说明文件
├── SKILL.md                          # 技能详细文档
├── scripts/
│   ├── click_next.js                 # 点击「下一页」按钮
│   ├── click_prev.js                 # 点击「上一页」按钮
│   ├── click_dynamic.js              # 点击「动态」标签
│   ├── check_page.js                 # 读取当前页码
│   ├── extract_images.js             # 提取当前页所有图片URL
│   ├── batch_scrape.ps1              # 批量翻页（仅文本）
│   ├── batch_scrape_with_images.ps1  # 批量翻页（文本+图片）⭐推荐
│   ├── retry_page.ps1                # 单页重试（某页失败时用）
│   ├── download_images.py            # 批量下载图片
│   └── build_markdown.py             # 解析数据 + 生成 Markdown
└── references/
    └── troubleshooting.md            # 排障指南（遇到问题先看这个）
```

## 常见问题

| 问题 | 解决办法 |
|------|----------|
| 翻页后内容没变 | 等待时间不够，把脚本里 `Start-Sleep` 改成 6 秒 |
| 图片下载 403 | CDN 防盗链，脚本已内置 Referer 头，通常能解决 |
| 抓出来条数比页面显示的少 | 纯图片动态可能漏掉，见 `references/troubleshooting.md` |
| Mac 上 PowerShell 报错 | 先装 PowerShell：`brew install powershell` |
| Windows 中文乱码 | PowerShell 里先执行 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` |

更多问题看 `references/troubleshooting.md`。

## 注意事项

- 本工具仅用于**个人数据备份**，请勿用于批量爬取他人数据
- 磁场社区登录态约 10 分钟过期，长时间抓取可能需要重新登录
- 图片存储在七牛云 CDN，下载速度取决于网络环境

## 作者

荷荷 · 用 AI 工具提升效率

---

*如果这个工具帮到了你，点个 ⭐ Star 支持一下~*
