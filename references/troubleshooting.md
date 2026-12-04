# 磁场社区动态导出 · 旧版排障

新版采集与续跑使用 [浏览器采集说明](browser-collection.md)。以下命令适用于旧 Shell 和 PowerShell 工具。历史数据的整页图片按页归档。

## 常见问题与解决方案

### 1. 页面跳转到登录页

**症状**: `get text body` 返回内容包含"扫码登录"、"请使用磁场App扫一扫登录"

**原因**: 浏览器 session 未登录或登录已过期

**解决**:
- 使用 `--headed` 模式启动浏览器，让用户看到页面
- 提示用户手动扫码/账号密码登录
- 登录成功后重新打开目标 URL

### 2. 翻页后页面内容不变（所有 page 文件相同）

**症状**: 每个页面文件的字符数完全一致

**原因**: 
- JS 变量重复声明导致 `eval` 报错，翻页实际未执行
- 等待时间不足，点击了但页面没来得及切换就保存了

**解决**:
- 使用 IIFE 包装所有 JS: `(function(){ ... })()`
- 增加等待时间到 4 秒
- 每次翻页后用 `check_page.js` 验证页码确实变化

### 3. 某些页面文件只有 ~19 字符

**症状**: 大部分页面几百到上千字符，个别只有十几个字符

**原因**: 网络波动导致该页动态列表区域未渲染完成

**解决**: 用 `retry_page.ps1` 单独重试该页，增加等待时间到 5 秒

### 4. PowerShell 变量泄露报错

**症状**: 脚本执行时出现意外的变量替换错误

**原因**: PowerShell 双引号字符串中的 `$var` 会被解析

**解决**:
- 使用 `'text' + $var + 'text'` 字符串拼接代替 `"text $var text"`
- 或使用单引号包裹静态文本部分
- 避免 `$line`、`$pad`、`$f` 这类容易冲突的变量名

### 5. agent-browser 命令未找到

**症状**: `'agent-browser' is not recognized`

**解决**: `npm install -g agent-browser`

### 6. --auto-connect 连接失败

**症状**: `No running Chrome instance found`

**原因**: Chrome 未开启远程调试端口

**解决**: 改用内置浏览器: `agent-browser install` 然后 `agent-browser open`（不需要 --auto-connect）

### 7. 最终动态数量 < 官方显示数

**症状**: 官方显示 607 条，去重后只有 500+ 条

**可能原因**:
- 纯图片/视频动态无文字内容（`innerText` 获取不到）
- 已被删除的动态
- 相邻页面重叠导致去重过度

**应对**: 
- 检查是否有纯图片动态被遗漏（截图对比）
- 查看已保存页码并检查是否遗漏纯图卡片。需要重新获取时使用新版逐卡片采集。

### 8. 图片数量为0或远少于预期

**症状**: `extract_images.js` 返回的图片很少或为空

**原因**:
- 该页动态确实以文字为主，不含图片
- 图片是懒加载（滚动到可视区才渲染 background-image）
- 页面未完全加载就执行了提取

**解决**:
- 在 `get text body` **之后**再执行图片提取（确保 DOM 已完整）
- 增加等待时间
- 某些页面可能确实没有图片内容

### 9. 图片下载 403 Forbidden

**症状**: `download_images.py` 下载七牛云图片返回 403

**原因**: CDN 有防盗链检查 Referer 头

**解决**: 脚本已内置 `Referer: https://m.cichang.net/` 请求头。如果仍然失败，可尝试：
- 或在 markdown 中直接引用原始 URL 跳过本地下载

### 10. Windows GBK 编码错误

**症状**: `UnicodeEncodeError: 'gbk' codec can't encode character`

**解决**: Python 脚本避免 print 中文 emoji；PowerShell 控制台用 `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`
