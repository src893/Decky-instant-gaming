const element = scroller();
const rows = extractRows();
const atEnd = element.scrollTop + element.clientHeight >= element.scrollHeight - 4;
if (atEnd) element.scrollTop = element.scrollHeight;
else element.scrollTop += Math.round(element.clientHeight * SCROLL_STEP);
return { rows, atEnd, height: element.scrollHeight };
