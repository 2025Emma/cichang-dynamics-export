(function(){
  var links = Array.from(document.querySelectorAll('a'));
  var link = links.find(function(e) { return e.textContent.includes('动态'); });
  if (link) {
    link.click();
    return 'clicked dynamic tab';
  }
  return 'dynamic link not found';
})()
