(function(){
  var btns = document.querySelectorAll('button');
  var prevBtn = btns[btns.length - 2];
  if (prevBtn && !prevBtn.disabled) {
    prevBtn.click();
    return 'clicked prev';
  }
  return 'no button or disabled: ' + (prevBtn ? 'disabled' : 'not found');
})()
