# Readme

> 一键批量导出磁场（cichang.net）诺言社区指定会员的可见动态，生成 Markdown 文档，并把配图保存到本地。

## 这是什么？

磁场社区（诺言）是一个私密会员社区，网页版不支持批量导出。这个工具可以做到下面三件事。

- 🚀 **自动翻页**，导出当前账号可以看到的历史动态，遇到中断可以续跑。
- 📸 **自动下载配图**，把图片放在 Markdown 旁边的附件目录里。
- 📝 **生成 Markdown**，按时间排序，保留正文、标签、转发、互动数据和原帖链接。

## 🚀 以 WorkBuddy 为例

也可以在 Codex 或其他能安装 Skill、操作浏览器的 Agent 中使用。下面的提示词可以直接发给你常用的 Agent。

### 第 1 步 · 打开 WorkBuddy

已经在用 WorkBuddy 或其他 Agent 的朋友，可以直接看第 2 步。[下载 WorkBuddy](https://www.codebuddy.cn/fission/?inviteCode=z9txsq0f0fipxay)

### 第 2 步 · 获取你的会员 ID

1. 用电脑浏览器打开 [磁场诺言社区](https://m.cichang.net/community/595312894dd6a31af80a80d5)，扫码登录。
2. 打开个人主页，找到头像旁边的数字会员 ID。已经打开要导出的个人主页时，也可以直接把主页链接发给 Agent。

![会员 ID 位置示意](images/find-member-id.jpg)

### 第 3 步 · 把这段话发给 Agent

把 `XXXX` 换成你的会员 ID。也可以把提供会员 ID 的整行换成目标个人主页的链接。

```text
请帮我使用 cichang-dynamics-export 导出磁场动态。
如果还没有这个 Skill，请从下面的仓库获取并安装完整的技能包，再运行：
https://github.com/2025Emma/cichang-dynamics-export

我已经在电脑浏览器打开并登录了诺言社区：
https://m.cichang.net/community/595312894dd6a31af80a80d5

目标会员 ID 是 XXXX。
请优先使用我已登录的页面，导出该会员的全部可见动态，
写入 Markdown 文件，并把配图保存到同级目录。
如果需要我重新扫码，请告诉我。完成后把文件和配图目录的位置发给我。
```

Agent 会准备 Skill、翻页、下载配图并生成 Markdown。中途需要重新登录时，按提示扫码，Agent 可以从已保存的页面继续。技术步骤见 [Skill 说明](SKILL.md)。

---

## 注意事项

- 用于备份自己的动态，或已经获准保存的内容。
- 归档时，把 Markdown 和配图目录放在一起。

## 作者

荷荷 · 更多内容详见【荷荷的 AI 炼金坊】

![荷荷的 AI 炼金坊](images/author-qr.jpg)

---

*如果这个工具帮到了你，点个 ⭐ Star 支持一下~*
