() => {
  const base = document.URL;
  const firstCard = document.querySelector('[id^="moment-"]');
  const profileLines = document.body.innerText.split('\n').map(line => line.trim()).filter(Boolean);
  const idLine = profileLines.slice(0, 20).findIndex(line => /^ID\s*[:：]\s*\d+$/i.test(line));
  const countLabel = profileLines.slice(0, 24).findIndex((line, index) => (
    line === '动态' && /^\d[\d,]*$/.test(profileLines[index - 1] || '')
  ));
  const count = countLabel < 0 ? null : Number(profileLines[countLabel - 1].replace(/,/g, ''));
  const marker = [...document.querySelectorAll('span.m-x-20.f18')].find(node => (
    /^\d+\s*\/\s*\d+$/.test(node.textContent.trim())
  ));
  const pagination = marker?.textContent.match(/(\d+)\s*\/\s*(\d+)/);
  const next = marker?.nextElementSibling;
  const empty = !firstCard && count === 0 && profileLines.some(line => (
    /^(暂无(?:任何)?动态|还没有(?:发布)?动态|没有动态)[哦。！!]?$/.test(line)
  ));

  function absolute(raw) {
    if (!raw) return '';
    try {
      const url = new URL(raw, base);
      return ['https:', 'http:'].includes(url.protocol) ? url.href : '';
    } catch {
      return '';
    }
  }

  function mediaUrl(raw) {
    const link = absolute(raw);
    if (!link) return '';
    const url = new URL(link);
    return url.origin === 'https://m.cichang.net' && url.pathname === '/_next/image'
      ? absolute(url.searchParams.get('url')) : link;
  }

  function lineText(node) {
    if (node.nodeType === 3) return node.textContent;
    if (node.nodeName === 'BR') return '\n';
    if (node.nodeName === 'IMG') return node.getAttribute('alt') || '';
    return [...node.childNodes].map(lineText).join('');
  }

  function post(card) {
    const children = [...card.children];
    const header = children.find(node => node.querySelector('.nickname, .t-gray.f12'));
    const text = children.find(node => node.matches('.m-t-10.f16, .m-t-10.f14'));
    const own = selector => [...card.querySelectorAll(selector)].filter(node => (
      node.closest('[id^="moment-"]') === card
    ));
    const paragraphs = text ? [...text.querySelectorAll('.paragraph, p')] : [];
    const body = paragraphs.length ? paragraphs.map(lineText) : text ? [lineText(text)] : [];
    const links = own('a[href]').filter(node => !node.querySelector('button')).flatMap(node => {
      const url = absolute(node.getAttribute('href'));
      return url ? [{
        url,
        title: node.querySelector('h2')?.textContent.trim() || node.textContent.trim(),
        summary: node.querySelector('[title]')?.getAttribute('title') || ''
      }] : [];
    });
    const assets = own('img[alt="image"], .image-list img, .image-list [style*="background-image"], video, audio, video source, audio source').flatMap(node => {
      const background = node.getAttribute('style')?.match(/background-image\s*:\s*url\(["']?([^"')]+)["']?\)/)?.[1];
      const src = mediaUrl(node.getAttribute('src') || background);
      const poster = mediaUrl(node.getAttribute('poster'));
      const kind = node.closest('video') ? 'video' : node.closest('audio') ? 'audio' : 'image';
      return src || poster ? [{ kind, src, poster }] : [];
    });
    const repost = card.querySelector('[id^="moment-"][id$="-repost"]');
    const actionBar = own('.commentBtn')[0]?.parentElement;
    const stats = actionBar ? [
      actionBar.querySelector('a button')?.textContent.trim() || '',
      actionBar.querySelector('.commentBtn')?.textContent.trim() || '',
      actionBar.querySelector('.likeBtn')?.closest('button')?.textContent.trim() || ''
    ] : [];
    const id = card.id.replace(/^moment-/, '').replace(/-repost$/, '');
    return {
      id, url: absolute('/moments/' + id),
      author: header?.querySelector('.nickname')?.textContent.trim() || '',
      date: header?.querySelector('.t-gray.f12')?.textContent.trim() || '',
      body, links, assets, stats, repost: repost ? post(repost) : null
    };
  }

  const cards = firstCard ? [...firstCard.parentElement.children].filter(node => (
    node.id?.startsWith('moment-') && !node.id.endsWith('-repost')
  )) : [];
  const singlePage = !marker && (empty || (cards.length > 0 && cards.length === count));
  return {
    version: 1, profileUrl: base,
    memberId: idLine >= 0 ? profileLines[idLine].split(/[:：]/)[1].trim() : '',
    memberName: idLine > 0 ? profileLines[idLine - 1] : '',
    profileCount: count,
    page: pagination ? Number(pagination[1]) : singlePage ? 1 : null,
    totalPages: pagination ? Number(pagination[2]) : singlePage ? 1 : null,
    last: singlePage || (next?.tagName === 'BUTTON' && (next.disabled || next.hasAttribute('disabled'))),
    empty, items: cards.map(post)
  };
}
