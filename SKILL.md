---
name: cichang-dynamics-export
description: 从已登录的磁场（cichang.net）诺言社区导出指定会员可见的全部动态为 Markdown，保留原帖、正文、转发与逐帖配图，支持校验分页和中断续跑。适用于磁场动态备份、帖子下载和历史动态整理。
category: 其他自建
author: 荷荷
type: 数据抓取
---

# 磁场社区动态导出

## 确认目标

- 接受已打开的个人主页，或社区链接加页面显示的数字会员 ID。默认社区 ID 为 `595312894dd6a31af80a80d5`。输出目录默认当前工作目录，默认下载图片。
- 优先复用用户已登录的目标标签页。目标不在当前页面时，从社区的会员搜索或列表进入主页，再核对页面上的会员 ID。个人主页路由 ID 和页面显示的数字会员 ID 是不同字段。若用户只给主页，从页面读取数字 ID。
- 确认已进入该会员的「动态」列表。全量导出使用无筛选的列表。用应用正常的登录流程恢复会话。

## 采集与验收

使用 `scripts/capture_page.js` 从每张动态卡片读取正文、时间、ID、原帖、附件、转发和互动。使用 `scripts/export_dynamics.py` 保存断点和生成结果。运行需要 Python 3.9 或以上。

1. 为本次会员在本地选一个可重用的断点目录。每页按实际页码保存，网页加载慢时等待页码和卡片稳定。浏览器通道任选其一。
   - 已打开的浏览器标签页优先走 [浏览器采集说明](references/browser-collection.md) 中的本地接收器。依照当前浏览器工具的文档操作已有会话。
   - 如果目标主页已经在登录的 `agent-browser` 会话中，使用同一脚本的 `collect --session <会话名>`。先切到目标标签页，使用该会话当前的页面。
2. 中断后使用原断点目录查看 `status`。从最后已验证的页继续翻；如果浏览器回到第一页，校对已保存页的卡片 ID 并顺序翻回断点。身份、主页或分页总数变化时核对实时列表，再决定是否用新目录重采。
3. 确认页码连续且下一页按钮到达禁用状态后运行 `render`。单页无分页控件时以主页计数与卡片数匹配验收，空列表需有明确的空状态。渲染按动态 ID 去重，报告主页显示数和实际条数。
4. 核对返回的 `complete`、动态总数和配图结果。分享 Markdown 和同级附件目录，说明主页计数差异及下载失败。视频保留原链接，下载失败的图片在对应动态保留来源。

```bash
python3 scripts/export_dynamics.py --state-dir <断点目录> --member-id <数字ID> status
python3 scripts/export_dynamics.py --state-dir <断点目录> --member-id <数字ID> render --output <输出.md>
```

其他社区加 `--community-id <社区ID>`。仅保留在线图片链接时在 `render` 后加 `--no-images`。已有 Markdown 默认保留，明确重建时加 `--overwrite`，已下载的附件可复用。

## 历史归档

使用 `scripts/build_markdown.py` 转换现存的 `page_*.txt` 和 `page_images_*.json`，兼容 UTF-8 和带 BOM 的 UTF-16。历史整页图片清单只确定页面归属，按页附在文末。旧 Shell 和 PowerShell 采集脚本、图片下载兼容命令及相关排障见 [旧版排障指南](references/troubleshooting.md)。
