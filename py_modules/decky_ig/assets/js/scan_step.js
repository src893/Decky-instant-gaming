const BOTTOM_TOLERANCE_PX = 4;
const element = scroller();
const rows = extractRows();
const atEnd = element.scrollTop + element.clientHeight >= element.scrollHeight - BOTTOM_TOLERANCE_PX;
if (atEnd) element.scrollTop = element.scrollHeight;
else element.scrollTop += Math.round(element.clientHeight * SCROLL_STEP);
return { rows, atEnd, height: element.scrollHeight };
