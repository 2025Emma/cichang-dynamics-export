# 磁场社区动态导出工具

> 一键批量导出磁场（cichang.net）诺言社区任意会员的全部动态，生成结构化 Markdown 文档，图片自动下载到本地。

## 这是什么？

磁场社区（诺言）是一个私密会员社区，网页版不支持批量导出。这个工具可以：

- 🚀 **自动翻页**抓取指定会员的全部历史动态
- 📸 **自动下载**动态中的所有图片到本地
- 📝 **生成 Markdown** 文档，按时间排序、带标签和互动数据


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
请通过 chrome 浏览器，访问 https://m.cichang.net/community/595312894dd6a31af80a80d5，
我当前已经打开了，你在这个社区中找到会员 ID 为 357768 的会员，
把她所有的动态都找出来，并且写入 markdown 文件。
```

然后等一会儿，AI 会自动帮你翻页、下载图片、生成 Markdown 文件。

> ⚠️ **提示**：如果数据量大（几百条动态），中间可能需要你再次扫码登录。看到扫码提示就扫一下，AI 会接着继续干活。

---


## 注意事项

- 本工具仅用于**个人数据备份**，请勿用于批量爬取他人数据
- 磁场社区登录态约 10 分钟过期，长时间抓取可能需要重新登录
- 图片存储在七牛云 CDN，下载速度取决于网络环境

## 作者

荷荷 ·更多内容详见【荷荷的 AI 炼金坊】
[[附件/e8fe6105bdb1663349cde244261b9a2e_MD5.jpg|Open: 6fb6d715e56663ec5a6131c70f451664.jpg]]
![[附件/e8fe6105bdb1663349cde244261b9a2e_MD5.jpg]]
---

*如果这个工具帮到了你，点个 ⭐ Star 支持一下~*
