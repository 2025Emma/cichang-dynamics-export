var tabs = document.querySelectorAll("a");
var result = [];
tabs.forEach(function(t) {
  var txt = t.textContent || "";
  if (txt.includes("用户") || txt.includes("动态")) {
    result.push({text: txt.substring(0,30), href: t.href});
  }
});
JSON.stringify(result);
