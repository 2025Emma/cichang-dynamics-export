# 已登录浏览器的采集步骤

从技能源目录启动本地接收器。将 `--state-dir` 指向本次会员专用的本地目录，续跑时复用该路径。

```bash
python3 scripts/export_dynamics.py --state-dir <断点目录> --member-id <数字ID> serve
```

脚本打印一个绑定到本机 `127.0.0.1` 的随机路径。只在该地址提交逐页动态数据。脚本校验会员和社区，按实际页码原子保存 JSON，回复已保存页数、预期总页数、唯一动态数和 `complete`。采集结束后关闭本地标签页并结束接收器。

## 在 Codex 浏览器工具中运行

使用文档中的 `cua_repl` 和浏览器工具绑定用户已打开的个人主页。可以打开一个进入同一主页的新标签页来清除筛选并保留用户原页面。另开本地接收器标签页。以下示例中的 `feed` 和 `receiver` 是这两个标签页的浏览器句柄。

```javascript
const capture = await receiver.playwright.evaluate(() => document.querySelector('#capture').value);
const readPage = () => feed.playwright.evaluate('(' + capture + ')()');
const pager = feed.playwright.locator('span.m-x-20.f18');
const next = feed.playwright.locator('span.m-x-20.f18 + button');
const savePage = async page => {
  await receiver.playwright.locator('#payload').fill(JSON.stringify(page));
  await receiver.playwright.getByRole('button', { name: 'Save local page' }).click();
  const error = (await receiver.playwright.locator('#error').innerText()).trim();
  if (error) throw new Error(error);
  const state = JSON.parse(await receiver.playwright.locator('#status').innerText());
  if (state.savedPages < page.page) throw new Error('当前页未保存');
  return state;
};
```

1. 查看接收器状态和真实页面。已在第一页时执行 `savePage(await readPage())`；在更靠后的页面时，先确认连续的已有断点。返回的 `memberId` 对应用户指定的会员号。
2. 下一页按钮可用时点击一次。使用 `pager.filter({hasText: new RegExp('^' + expected + /\s*\/\s*/.source + total + '$')}).waitFor({state:'visible', timeout:35000})` 等目标页码。再运行 `readPage()`，确认页码正确并且有新卡片后保存。若工具的单次调用时限较短，分段等待并在下次调用先看当前页码。
3. 若按钮已点击但页码暂时为空、卡片为空或接收器报告没有新 ID，继续观察同一页加载。若恢复后仍是旧页，再按可见下一页按钮重试。不要把循环编号作为已采集页码。
4. 接收器接受重复提交同一页的相同 ID 顺序。续跑时从最后已保存页接着翻；若页面回到第一页，逐页用接收器对照已保存的 ID，再向后翻。列表发生变化导致接收器拒绝覆盖时保留断点，重新核对目标和筛选。
5. `complete: true` 后生成 Markdown，再核对文件及附件。遇到图片 403 或错误类型时，保留原帖和图片来源，报告失败张数。

如果此轮图片普遍出现 `Connection refused`，并确认本地配置的代理已停止运行，先恢复代理，或在允许直接访问磁场的环境中，仅对本次进程将磁场媒体域名加入 `NO_PROXY`。随后用原断点和 `render --overwrite` 重建 Markdown，已下载的文件会复用。

```bash
NO_PROXY="${NO_PROXY:+$NO_PROXY,}m.cichang.net,public.qn.cichang.net,magnet-file.qn.cichang.net" \
  python3 scripts/export_dynamics.py --state-dir <断点目录> --member-id <数字ID> render --output <输出.md> --overwrite
```

## 已登录的 agent-browser 会话

只在目标主页已打开、正常登录且处于「动态」列表时启动采集。使用会话本身的启动、登录和切换标签能力。现有普通 Chrome 当无法由该 CLI 连接时，走上面的已登录浏览器通道。

```bash
python3 scripts/export_dynamics.py --state-dir <断点目录> --member-id <数字ID> collect --session <会话名>
```

其他浏览器工具也可执行同一段只读的 `capture_page.js`，并把返回的页面对象保存为 UTF-8 JSON。用同一脚本的 `ingest <页面文件.json>` 逐页验收和保存。
