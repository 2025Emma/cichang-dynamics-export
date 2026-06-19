var navItems = document.querySelectorAll('.nav-item, [class*="tab"], footer a, .fixed-bottom a');
var result = [];
navItems.forEach(function(item) {
  var text = item.textContent || '';
  if (text.includes('会员') || text.includes('我的')) {
    result.push({text: text.trim(), href: item.href || ''});
    item.click();
  }
});
JSON.stringify(result);
