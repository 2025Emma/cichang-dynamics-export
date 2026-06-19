(function(){
  var btns = document.querySelectorAll('button');
  var nextBtn = btns[btns.length - 1];
  if (nextBtn && !nextBtn.disabled) {
    nextBtn.click();
    return 'clicked next';
  }
  return 'no button or disabled: ' + (nextBtn ? 'disabled' : 'not found');
})()
