(function(){
  // Extract all content images from the current page (dynamics feed)
  // Images are loaded as CSS background-image, not <img> tags
  var all = document.querySelectorAll("*");
  var images = [];
  for (var i = 0; i < all.length; i++) {
    var el = all[i];
    var style = window.getComputedStyle(el);
    var bg = style.backgroundImage;
    if (bg && bg !== "none" && bg.indexOf("url") !== -1) {
      var match = bg.match(/url\(["']?(.*?)["']?\)/);
      var url = match ? match[1] : "";
      if (url && url.indexOf(".svg") === -1) {
        images.push({
          url: url,
          w: el.offsetWidth,
          h: el.offsetHeight,
          cls: (el.className || "").substring(0, 50)
        });
      }
    }
  }
  
  // Also check <img> tags that are actual photos (not avatars/icons)
  var imgTags = document.querySelectorAll("img");
  for (var j = 0; j < imgTags.length; j++) {
    var img = imgTags[j];
    var src = img.src || "";
    if (src.indexOf("avatar") === -1 && 
        src.indexOf(".svg") === -1 &&
        src.indexOf("icon") === -1 &&
        src.indexOf("/images/") === -1 &&
        img.naturalWidth > 50) {
      images.push({
        url: src,
        w: img.naturalWidth,
        h: img.naturalHeight,
        tag: "img"
      });
    }
  }
  
  return JSON.stringify({
    pageImages: images
  });
})()
