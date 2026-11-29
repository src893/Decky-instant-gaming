const element = scroller();
window.__digScroll = element.scrollTop;
element.scrollTop = 0;
return true;
